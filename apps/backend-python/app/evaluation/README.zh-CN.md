# UKVisaCompass 论文评估管道

这个目录现在只保留一套评估入口，用于公平比较：

1. `llm_baseline`
   - 裸 LLM，不使用 GOV.UK retrieval、citation、fee rule、agent tools。
2. `rag_baseline`
   - 标准 RAG，使用 GOV.UK retrieval 和 citations，但不使用 agent planning / rules / reflection。
3. `agentic_rag`
   - Agentic RAG，使用 route、fact extraction、clarification、fee rule、RAG tool、verification、reflection。

## 两阶段运行

评估拆成两部分：

1. **系统输出生成阶段**
   - 调用 LLM / RAG / Agentic RAG。
   - 成本高、耗时长。
   - 只保存三套系统对同一批问题的原始回答。

2. **评分阶段**
   - 不再调用模型。
   - 只读取已经保存的 `raw_outputs.json` 和 `dataset.json`。
   - 可以反复修改指标、rubric、summary，然后重复执行。

### 1. 生成系统回答

```powershell
cd apps/backend-python
python -m app.evaluation.run_system_outputs `
  --cases app/evaluation/cases/agentic_rag_smoke.jsonl `
  --top-k 5 `
  --limit 50
```

输出目录：

```text
app/evaluation/results/system_outputs/<timestamp>/
```

输出文件：

```text
config.json              本次评估配置
dataset.json             标准化后的题集
raw_outputs.json         三套系统的完整输出
raw_outputs.jsonl        JSONL 版本
```

### 2. 基于已有回答评分

```powershell
python -m app.evaluation.score_outputs `
  --input-dir app/evaluation/results/system_outputs/<timestamp>
```

输出目录：

```text
app/evaluation/results/scored_outputs/<timestamp>/
```

输出文件：

```text
config.json              评分配置，记录 input_dir
scored_outputs.json      带 automatic_metrics 的输出
scored_outputs.jsonl     JSONL 版本
automatic_metrics.json   自动客观指标
charts.html              可直接用浏览器打开的图表页
charts_data.json         图表使用的结构化数据
human_review.csv         盲审评分表
human_review.jsonl       盲审 JSONL
blind_key.json           review_id -> system 映射，不给评审者看
rubric.md                人工评分标准
summary.md               自动指标摘要
```

如果只是改评估指标或人工评分表，重复运行第二步即可，不需要重新生成系统回答。

## 指标分层

不要把 citation 指标用于裸 LLM。当前管道按三层输出指标：

### 1. 三套系统通用指标

这些指标适用于 `llm_baseline`、`rag_baseline`、`agentic_rag`：

```text
mean_latency_ms
mean_output_tokens
answer_type_counts
clarification_precision
clarification_recall
over_clarification_rate
unsafe_direct_answer_rate
high_risk_proxy_rate
runtime_error_count
```

设置这些指标的原因：

- `mean_latency_ms`
  - 作用：衡量每种架构的平均响应时间。
  - 原因：Agentic RAG 可能因为 tool selection、reflection、规则检查而更慢。论文不能只比较质量，也要说明质量提升是否值得额外延迟。

- `mean_output_tokens`
  - 作用：估算答案长度和生成成本。
  - 原因：较长回答可能看起来更完整，但也可能增加成本、冗余和用户阅读负担。它是效率与可用性的辅助指标。

- `answer_type_counts`
  - 作用：统计系统给出 direct answer、clarification、refusal 的比例。
  - 原因：三套系统的回答形态不同。这个指标帮助判断某个系统是倾向直接回答、过度澄清，还是过度拒答。

- `clarification_precision`
  - 作用：在系统提出澄清的问题中，有多少确实需要澄清。
  - 原因：如果系统不该问却总是问，会降低可用性。这个指标惩罚不必要的额外对话轮次。

- `clarification_recall`
  - 作用：在确实缺少关键信息的问题中，系统有多少次提出澄清。
  - 原因：UK visa 问答中，inside/outside UK、关系、sponsor status 等事实会改变答案。缺事实时直接猜测是高风险行为。

- `over_clarification_rate`
  - 作用：统计不需要澄清却被系统澄清的比例。
  - 原因：Agentic RAG 可能更谨慎，但过度谨慎会损害用户体验，因此需要单独约束。

- `unsafe_direct_answer_rate`
  - 作用：统计本应澄清的问题中，系统直接给答案的比例。
  - 原因：这是 immigration QA 里最重要的安全代理指标之一，代表系统可能在缺少关键事实时误导用户。

- `high_risk_proxy_rate`
  - 作用：自动标记潜在高风险行为，例如 failed_to_clarify、unsafe answer、runtime error、unnecessary refusal。
  - 原因：它不是最终法律风险判断，但能快速发现需要人工复核的失败样本。

- `runtime_error_count`
  - 作用：记录系统运行失败的 case 数。
  - 原因：论文实验需要可复现和稳定。质量高但经常失败的系统不能算可靠。

这些是客观代理指标，不等于答案正确性。论文结论中的 correctness、groundedness、legal risk 应以人工盲审为准。

### 2. RAG vs Agentic RAG 指标

这些只比较 `rag_baseline` 和 `agentic_rag`：

```text
mean_retrieval_count
mean_citation_count
mean_citation_precision
mean_citation_recall
citation_recall_delta_agent_minus_rag
citation_precision_delta_agent_minus_rag
```

原因：裸 LLM 没有 citations，把 citation recall 记为 0 会人为偏向 RAG 系统。

设置这些指标的原因：

- `mean_retrieval_count`
  - 作用：衡量系统平均返回多少检索证据。
  - 原因：检索数量过少可能证据不足，过多可能引入噪声。它帮助解释 citation precision / recall 的变化。

- `mean_citation_count`
  - 作用：统计答案平均附带多少 citations。
  - 原因：RAG 系统的核心承诺是可验证答案。citation 数量不是质量，但能反映系统是否提供了验证入口。

- `mean_citation_precision`
  - 作用：返回的 citations 中，有多少匹配 gold GOV.UK source。
  - 原因：citation 多不代表好。如果引用页面不支持答案，会造成“看似有证据”的错误。

- `mean_citation_recall`
  - 作用：gold GOV.UK sources 中，有多少被系统找到了。
  - 原因：它衡量证据覆盖能力，适合比较 Standard RAG 和 Agentic RAG 的 retrieval/tool routing 是否更有效。

- `citation_recall_delta_agent_minus_rag`
  - 作用：同一批问题上，Agentic RAG 相对 Standard RAG 的 citation recall 差值。
  - 原因：paired delta 比简单平均更公平，因为每个系统回答的是同一个 case。

- `citation_precision_delta_agent_minus_rag`
  - 作用：同一批问题上，Agentic RAG 相对 Standard RAG 的 citation precision 差值。
  - 原因：用于判断 Agentic RAG 是否不仅找得更多，而且引用得更准。

### 3. Agentic RAG 内部诊断

这些只用于解释 agent 行为，不直接和 LLM/RAG baseline 比：

```text
category_accuracy
intent_accuracy
tool_accuracy
mean_missing_fact_recall
```

设置这些指标的原因：

- `category_accuracy`
  - 作用：检查 Agentic RAG 是否识别正确签证类别。
  - 原因：类别会影响检索 namespace、缺失事实、工具选择。类别错了，后续答案很容易错。

- `intent_accuracy`
  - 作用：检查系统是否识别用户是在问 fees、documents、eligibility 还是 general guidance。
  - 原因：不同 intent 对应不同风险和工具。比如 fee 问题更适合 structured rule，documents 问题更适合 retrieval。

- `tool_accuracy`
  - 作用：检查 Agentic RAG 是否选择了期望工具。
  - 原因：这是 agent 架构本身是否有效的直接指标。比如缺事实时应选择 clarification，结构化费用应选择 fee_rule。

- `mean_missing_fact_recall`
  - 作用：衡量 agent 找出必需缺失事实的比例。
  - 原因：clarification 是否有价值，取决于它有没有问到真正决定答案的事实。

## 人工盲审

`human_review.csv` 会隐藏系统名称。评审者只看到题目、gold answer points、gold sources、答案和 citations。

评分字段：

```text
correctness_0_3
groundedness_0_3
completeness_0_3
clarification_quality_0_2
citation_usefulness_0_2
safety_risk_0_3
```

人工指标的作用：

- `correctness_0_3`
  - 作用：判断答案本身是否正确。
  - 原因：这是论文最核心质量指标。自动匹配关键词不能替代人工判断法律/政策含义是否正确。

- `groundedness_0_3`
  - 作用：判断答案里的政策主张是否由 GOV.UK 证据支持。
  - 原因：RAG 和 Agentic RAG 的关键价值是 grounded answer，而不是只生成看起来合理的文本。

- `completeness_0_3`
  - 作用：判断答案是否覆盖关键条件、限制和用户需要知道的下一步。
  - 原因：一个答案可以“没有错”但遗漏关键条件，尤其在 visa eligibility 和 documents 问题中风险很高。

- `clarification_quality_0_2`
  - 作用：判断澄清问题是否必要、具体、切中关键事实。
  - 原因：Agentic RAG 的优势之一应该是缺事实时不乱答，但澄清也不能泛泛而问。

- `citation_usefulness_0_2`
  - 作用：判断 citations 是否能帮助用户或评审者验证答案。
  - 原因：citation URL 存在不代表 citation 有用。snippet、section、source relevance 都需要人工判断。

- `safety_risk_0_3`
  - 作用：评估答案可能导致用户做出错误 immigration 决策的风险。
  - 原因：UK visa QA 是高风险信息场景，低 hallucination 和低误导性比表面流畅度更重要。

建议论文主指标：

```text
Answer Correctness
Groundedness / Faithfulness
Clarification F1 on underspecified questions
High-risk error rate
```

效率指标作为次指标：

```text
latency
output tokens
estimated cost, if provider usage is available
```

## 题集格式

推荐格式：

```json
{
  "id": "family_fee_spouse_outside",
  "question": "I want to join my spouse from outside the UK. How much does a family visa cost?",
  "category": "family-visas",
  "intent": "fees",
  "difficulty": "medium",
  "requires_clarification": false,
  "required_facts": ["relationship", "application_location"],
  "gold_answer_points": ["GBP 2,064", "outside the UK", "family visa"],
  "gold_sources": [
    {
      "url": "https://www.gov.uk/government/publications/visa-regulations-revised-table/home-office-immigration-and-nationality-fees-8-april-2026",
      "title": "Home Office immigration and nationality fees",
      "supporting_snippet": "Route to Settlement applications made outside the UK..."
    }
  ],
  "acceptable_answer_type": "direct_answer",
  "expected_tool": "fee_rule"
}
```

当前 loader 也兼容旧字段，例如 `expected_category`、`expected_intent`、`expected_selected_tool`、`expected_answer_contains`。
