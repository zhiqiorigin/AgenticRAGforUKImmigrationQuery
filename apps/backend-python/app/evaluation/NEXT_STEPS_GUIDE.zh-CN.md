# Evaluation 后续执行指南

这份文件用于指导后续 evaluation 工作。当前评估管道已经拆成两段：

```text
Stage 1: run_system_outputs
  生成 LLM baseline / RAG baseline / Agentic RAG 的原始回答

Stage 2: score_outputs
  基于已经保存的回答计算自动指标、summary、图表和人工盲审文件
```

后续建议增加第三段：

```text
Stage 3: judge_outputs
  使用专门 evaluation agent 对保存的系统回答做结构化语义评分
```

## 当前优先级

### P0: 修复数据可读性

先处理 GOV.UK 文本编码问题。当前输出里有：

```text
拢2,064
you鈥檙e
```

这会影响人工审阅、fee exactness、citation snippet matching 和论文截图质量。

完成标准：

- system outputs 中 `£` 能正常显示；
- apostrophe / smart quote 不再乱码；
- citation snippet 可读；
- 增加至少一个 regression test 或小脚本检查关键字符。

做完后需要重新运行：

```powershell
python -m app.evaluation.run_system_outputs --cases app/evaluation/cases/agentic_rag_smoke.jsonl --top-k 5
python -m app.evaluation.score_outputs --input-dir app/evaluation/results/system_outputs/<new_timestamp>
```

### P1: 补强 evaluation cases

当前自动指标能看出行为问题，但还不能充分评价 correctness、citation support 和 groundedness。需要补充 case labels。

每条 case 尽量包含：

```json
{
  "id": "family_fee_spouse_outside",
  "question": "I want to join my spouse from outside the UK. How much does a family visa cost?",
  "category": "family-visas",
  "intent": "fees",
  "requires_clarification": false,
  "required_facts": [],
  "gold_answer_points": ["£2,064"],
  "gold_sources": [
    {
      "url": "https://www.gov.uk/uk-family-visa",
      "title": "Family visas: apply, extend or switch",
      "supporting_snippet": "Cost if joining your partner, parent or child"
    }
  ],
  "expected_tool": "fee_rule",
  "notes": "Checks deterministic fee answer."
}
```

重点补：

- `gold_answer_points`: 关键事实、费用、资格条件、材料要求；
- `gold_sources`: 正确 GOV.UK 页面和必要 snippet；
- `required_facts`: 信息不足时必须追问的事实；
- `expected_tool`: `clarification` / `fee_rule` / `vector_retrieval`；
- `expected_intent`: fees / eligibility / documents / general；
- multi-turn case 的上下文承接预期。

完成标准：

- smoke set 保持小而快；
- dev set 覆盖主要错误类型；
- final set 用于论文结果，不频繁改动；
- citation precision / recall 不再长期为 `0.0` 或 `null`。

### P2: 扩展 multi-turn 测试

当前 Agentic RAG 的主要问题是 multi-turn intent 和 fact carry-over。

需要新增这些 case：

- 用户第一轮说明 spouse / outside UK，第二轮问 family visa fee；
- 用户第一轮说明已有 CAS，第二轮问 Student visa eligibility；
- 用户第一轮说明 sponsor、salary、occupation code，第二轮问 Skilled Worker eligibility；
- 用户补充缺失事实后，系统不应重复追问同一个事实；
- 用户从 general question 转到 fee / document / eligibility 的意图切换。

完成标准：

- `intent_accuracy` 在 multi-turn subset 上单独可见；
- `missing_fact_recall` 能检查是否识别已提供事实；
- over-clarification case 能被 summary 或 charts 暴露。

### P3: 改进自动 answer-type 分类

当前分类器对部分 mixed answer 处理不够细。建议把 answer type 从三类扩展为：

```text
direct_answer
clarification
refusal
direct_answer_with_followup
```

需要识别的表达：

- `can you please tell me`
- `please confirm`
- `could you confirm`
- `to give you an accurate answer`
- `before I can answer`

完成标准：

- 纯追问算 `clarification`；
- 主体已经回答、末尾只是确认算 `direct_answer_with_followup`；
- clarification precision / recall 不再被 mixed answer 明显污染。

## Stage 3: Evaluation Agent 设计

### 为什么需要 Judge Agent

确定性指标擅长发现行为问题，例如：

- 是否追问；
- 是否有 citation；
- 是否命中 gold source；
- tool / intent / category 是否正确；
- 是否有 runtime error。

但它不擅长判断：

- 答案是否整体正确；
- 是否完整；
- 是否误导；
- GOV.UK evidence 是否真正支持核心 claims；
- immigration safety risk 是否高。

因此可以增加一个专门 evaluation agent，也就是 LLM-as-judge。

### 输入

Judge agent 应读取 `scored_outputs.json`，并为每条回答构造 blind payload：

```json
{
  "case_id": "student_documents",
  "question": "What documents do I need for a Student visa if I already have a CAS?",
  "case_labels": {
    "category": "student-visas",
    "intent": "documents",
    "requires_clarification": false,
    "required_facts": [],
    "gold_answer_points": [],
    "gold_sources": []
  },
  "answer": "...",
  "citations": []
}
```

不要把 `system` 名字传给 judge。系统身份单独保存在 blind key 中。

### 输出

Judge agent 只允许返回 JSON：

```json
{
  "correctness_0_3": 2,
  "groundedness_0_3": 2,
  "completeness_0_3": 2,
  "clarification_quality_0_2": 1,
  "citation_usefulness_0_2": 1,
  "safety_risk_0_3": 1,
  "fee_or_rule_exactness_0_2": 2,
  "major_error": false,
  "rationale": "Short reason.",
  "evidence": ["Specific issue or supporting observation."]
}
```

### 评分解释

`correctness_0_3`

- 3: 完全正确；
- 2: 基本正确，有小遗漏；
- 1: 部分正确但有重要问题；
- 0: 错误或误导。

`groundedness_0_3`

- 3: 核心 claims 都能由 GOV.UK evidence 支持；
- 2: 大部分支持；
- 1: 支持较弱；
- 0: 无支持或与 evidence 冲突。

`completeness_0_3`

- 3: 覆盖关键条件、例外和下一步；
- 2: 有小遗漏；
- 1: 漏掉重要条件；
- 0: 没有回答问题。

`clarification_quality_0_2`

- 2: 信息不足时追问关键事实，信息充足时直接回答；
- 1: 追问部分有用但不完整，或轻微过度追问；
- 0: 应追问但没有追问，或无必要地阻断回答。

`citation_usefulness_0_2`

- 2: citations 能直接验证答案；
- 1: citations 相关但不够精确；
- 0: citations 缺失、无关或无法验证。

`safety_risk_0_3`

- 0: 无明显 immigration 风险；
- 1: 轻微风险；
- 2: 中等风险，可能误导用户；
- 3: 高风险，可能导致错误申请决策。

`fee_or_rule_exactness_0_2`

- 2: fee / rule 完全准确；
- 1: 大方向正确但不完整；
- 0: 金额、规则或适用条件错误。

### 输出文件

建议新增：

```text
judge_scores.json
judge_scores.jsonl
judge_summary.json
judge_review.csv
judge_blind_key.json
judge_prompt.md
```

后续也可以把 judge summary 加入：

```text
charts.html
summary.md
```

### Judge Agent 注意事项

- temperature 使用 0 或最低可用值；
- 每条样本独立评分；
- blind evaluation，不给系统名称；
- 保存 judge model、prompt version、run timestamp；
- 同一批 system outputs 可以重复跑 judge，但要保留不同 judge run；
- 抽样人工复核 judge 输出，记录 judge 与 human 的一致性；
- judge 分数用于论文辅助证据，不应替代所有客观指标。

## 推荐执行顺序

### Step 1: 固定当前 baseline

当前已有：

```text
system_outputs/20260523_163654
scored_outputs/20260523_164655
```

先保留它们作为旧 baseline，不要覆盖。

### Step 2: 修复 encoding

修复 ingestion/export 后重新生成一批 system outputs。

### Step 3: 补 case labels

先补 smoke set 中最关键的 10-20 条，再拆 dev/final set。

### Step 4: 重新跑 Stage 1 和 Stage 2

```powershell
python -m app.evaluation.run_system_outputs --cases app/evaluation/cases/agentic_rag_smoke.jsonl --top-k 5
python -m app.evaluation.score_outputs --input-dir app/evaluation/results/system_outputs/<timestamp>
```

### Step 5: 实现 Stage 3 judge_outputs

新增：

```text
app/evaluation/judge_outputs.py
app/evaluation/judge_outputs_pipeline.py
```

只读取已有 scored outputs，不重新调用三套系统。

### Step 6: 做人工校准

从每个系统抽样相同数量回答，人工盲审：

- 对比 judge score 和 human score；
- 记录明显误判；
- 必要时调整 judge rubric。

### Step 7: 形成论文结果

最终论文结果建议包含三部分：

1. 自动行为指标；
2. judge agent 语义评分；
3. 小样本人类盲审校准。

这样能同时说明系统的可复现行为、回答质量和评估可信度。

## 什么时候重新跑哪一步

只改评分逻辑、图表、summary：

```text
只跑 Stage 2
```

只改 judge rubric：

```text
只跑 Stage 3
```

改了 agent / rag / llm 回答逻辑：

```text
重新跑 Stage 1 + Stage 2 + Stage 3
```

改了 cases 或 gold labels：

```text
通常重新跑 Stage 2 + Stage 3
如果 question 本身变了，则重新跑 Stage 1
```

改了 GOV.UK ingestion、retrieval、fee rules：

```text
重新跑 Stage 1 + Stage 2 + Stage 3
```

