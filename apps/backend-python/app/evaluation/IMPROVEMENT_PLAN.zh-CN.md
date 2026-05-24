# Evaluation 提升计划

本文记录当前 `system_outputs/20260523_163654` 与
`scored_outputs/20260523_164655` 暴露的问题，以及下一步评估管道的改进方向。

## 当前结果暴露的问题

### 1. Standard RAG 缺少信息不足判断

当前 `rag_baseline` 在需要追问的 case 上仍然直接回答：

```text
clarification_recall = 0.0
unsafe_direct_answer_rate = 0.25
high_risk_proxy_rate = 0.25
```

这说明 RAG baseline 只要检索到相关 GOV.UK 文本，就倾向于生成答案，但不会先判断用户事实是否足够。

典型风险：

- 用户问 `How much does a family visa cost?`
- RAG 直接给费用，但实际缺少关系类型、境内/境外申请等关键信息。

论文中应把这类问题作为 Standard RAG 的主要局限：retrieval grounding 并不等于 safe policy answering。

### 2. Agentic RAG 的 multi-turn intent 识别仍不稳定

Agentic RAG 当前表现更稳：

```text
category_accuracy = 1.0
tool_accuracy = 0.9375
clarification_recall = 1.0
unsafe_direct_answer_rate = 0.0
```

但 intent accuracy 只有：

```text
intent_accuracy = 0.8125
```

失败主要集中在 multi-turn case：

- `family_fee_multiturn_conversation`: expected `fees`, actual `general`
- `student_eligibility_multiturn_cas`: expected `eligibility`, actual `general`
- `skilled_worker_eligibility_multiturn_sponsor_salary`: expected `eligibility`, actual `general`

这说明 agent 能选对签证类别，但对上下文承接后的真实用户意图理解还不够可靠。

### 3. Agentic RAG 有少量过度追问

当前结果：

```text
clarification_precision = 0.8
over_clarification_rate = 0.0625
```

这说明 Agentic RAG 有时在已经可以回答时仍然追问。一个具体问题是 multi-turn fact carry-over 不够强，用户前文已经提供的信息可能没有稳定进入后续事实判断。

### 4. GOV.UK 数据存在编码问题

输出中出现：

```text
拢2,064
you鈥檙e
```

这通常是 `£` 和智能引号在 ingestion、数据库存储、导出或终端显示链路中被错误解码。它会影响：

- 人工审阅可读性；
- fee exactness 自动匹配；
- citation snippet overlap；
- 论文中结果截图或附录质量。

### 5. Citation precision / recall 当前不可解释

当前输出：

```text
mean_citation_precision = 0.0
mean_citation_recall = null
```

这不应直接解读为 citations 全错。当前主要原因是 evaluation cases 缺少足够的 `gold_sources` 标注。没有 gold source，就无法客观判断引用是否命中正确 GOV.UK 页面或片段。

## 改进优先级

### P0: 修复评估数据可读性

- 修复 GOV.UK ingestion / DB / export 中的 encoding 问题。
- 增加 regression case，检查 `£`、apostrophe、smart quotes 是否正常。
- 重新生成 system outputs，避免旧错误污染评估结果。

### P1: 增强 evaluation case 标注

为 dev/final evaluation cases 补充：

- `gold_answer_points`
- `gold_sources`
- `expected_tool`
- `expected_intent`
- `required_facts`
- multi-turn 上下文中的 expected carried facts

没有这些标签，自动评估只能做行为 proxy，无法可靠评价 citation support、fee exactness 和 groundedness。

### P2: 加强 multi-turn evaluation

新增 multi-turn case 类型：

- 用户第一轮给 category，第二轮问 fee；
- 用户第一轮给 CAS/sponsor，第二轮问 eligibility；
- 用户第一轮给 salary/occupation code，第二轮要求判断 Skilled Worker eligibility；
- 用户补充信息后，系统不应重复追问已经给过的事实。

这些 case 应直接暴露 intent carry-over 和 fact carry-over 问题。

### P3: 改进自动 answer-type 分类器

当前分类器对部分追问句识别不够稳定。应补充：

- `can you please tell me`
- `please confirm`
- `to give you an accurate answer`
- `could you confirm`
- mixed answer + follow-up question 的分类策略

如果回答主体是直接建议，但最后附带确认问题，应单独标记为 `direct_answer_with_followup`，避免误伤 clarification 指标。

## 专门评估 Agent 的设计

可以加入一个专门的 evaluation agent，也就是 LLM-as-judge。但它应该作为第三类评分来源，而不是替代客观指标。

推荐三层评估：

```text
Stage 1: run_system_outputs
  -> 生成 LLM baseline / RAG baseline / Agentic RAG 原始回答

Stage 2: score_outputs
  -> 使用确定性代码计算客观指标和诊断指标

Stage 3: judge_outputs
  -> 使用专门评估 agent 对问题、gold labels、系统回答、citations 进行 rubric 评分
```

### Judge agent 输入

每条评估样本应提供：

```json
{
  "case_id": "...",
  "question": "...",
  "case_labels": {
    "category": "...",
    "intent": "...",
    "requires_clarification": true,
    "required_facts": [],
    "gold_answer_points": [],
    "gold_sources": []
  },
  "system": "agentic_rag",
  "answer": "...",
  "citations": []
}
```

### Judge agent 输出

建议输出结构化 JSON：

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
  "rationale": "short explanation",
  "evidence": ["specific issue or supporting point"]
}
```

### Judge agent 使用原则

- Blind evaluation：judge 不应知道答案来自 LLM、RAG 还是 Agentic RAG。
- Same rubric：三套系统必须使用同一套评分标准。
- Citation metrics 分层：LLM baseline 不因没有 citations 被扣 citation 分；citation usefulness 只在 RAG/Agentic RAG 或有 citation requirement 的样本上解释。
- Deterministic settings：temperature 设为 0 或尽可能低。
- 保存原始 judge prompt、judge model、judge output，方便论文复现。
- 抽样人工复核 judge 结果，避免 LLM judge 偏见或过度自信。

### 为什么不能只用 judge agent

LLM-as-judge 能评价 correctness、completeness、groundedness 这类语义质量，但它也会有偏见、误判和模型偏好。因此论文中更稳妥的做法是：

- 客观指标用于可复现的行为证据；
- judge agent 用于规模化语义评分；
- human blind review 用于最终可信度校准。

## 建议下一步实现

1. 新增 `judge_outputs.py`，读取 `scored_outputs/<timestamp>/scored_outputs.json`。
2. 对每条回答生成 blind review payload。
3. 调用 LLM judge，要求只返回 JSON。
4. 输出：
   - `judge_scores.json`
   - `judge_scores.jsonl`
   - `judge_summary.json`
   - `judge_review.csv`
5. 在 `charts.html` 中增加 judge 分数图表。

