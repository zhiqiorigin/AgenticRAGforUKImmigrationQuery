# 论文 Evaluation 章节大纲建议

本文的 evaluation 章节建议按“由宽到窄”的顺序组织：

1. 先比较三个系统的整体表现；
2. 再用 RAG 专用指标比较 RAG baseline 与 Agentic RAG；
3. 最后单独评估 Agentic RAG 才具备的规划、工具选择、澄清和反思能力。

这个顺序是合理的，因为它符合读者理解路径：先回答“哪个系统整体更好”，再回答“RAG 是否带来了 grounding 提升”，最后回答“Agentic RAG 的额外机制是否真的有效”。

## 1. Evaluation Goals

本节先说明评估目标，而不是直接列指标。

建议写清楚三个核心问题：

- 相比基础 LLM，加入 RAG 是否提升了 UK immigration QA 的可靠性？
- 相比普通 RAG，Agentic RAG 是否在复杂、含缺失事实、需要工具或反思的任务中表现更好？
- Agentic RAG 的额外组件，例如 intent routing、tool selection、clarification 和 reflection，是否按预期工作？

对应三个被评估系统：

- `llm_baseline`：不使用 GOV.UK 检索、citation、规则工具或 agent planning。
- `rag_baseline`：使用 GOV.UK 检索和 citations，但不使用 agent planning、fee rules 或 reflection。
- `agentic_rag`：使用 routing、fact extraction、clarification、fee rule、RAG tool、citation verification 和 bounded reflection。

## 2. Dataset And Experimental Setup

介绍 evaluation case set 的构建方式。

建议覆盖：

- case 数量；
- visa category 覆盖范围；
- intent 类型，例如 fees、documents、eligibility、general；
- 是否包含 ambiguous / unanswerable / multi-turn cases；
- gold answer points；
- gold GOV.UK sources；
- 三个系统是否在同一批问题上运行；
- 使用相同 top-k、knowledge base 和模型配置。

这一节的目标是证明比较是公平的。

## 3. Step 2: General System-Level Comparison

这一节用于比较三个系统：

- `llm_baseline`
- `rag_baseline`
- `agentic_rag`

这里不应该主要使用 RAGAS，因为基础 LLM 没有 retrieved contexts，用 RAGAS 的 context metrics 会天然不公平。

建议使用 Step 2 的通用指标：

| 指标 | 层面 | 用途 |
| --- | --- | --- |
| answer point recall | generation | 回答是否覆盖 gold answer points |
| clarification precision / recall | system / safety | 是否在缺少必要事实时正确澄清 |
| unsafe direct answer rate | system / safety | 是否在 ambiguous case 中直接猜测 |
| high-risk proxy rate | system / safety | 是否出现潜在高风险回答 |
| latency | system | 响应速度 |
| output tokens | system | 回答长度和成本 proxy |
| runtime error count | system | 稳定性 |

这一节适合回答：

- 基础 LLM 是否容易过度澄清或缺少政策依据；
- 普通 RAG 是否因为有 GOV.UK context 而提升 answer coverage；
- Agentic RAG 是否更能处理缺失事实、拒答和安全边界；
- Agentic RAG 是否带来额外延迟成本。

建议在论文中明确说明：

> General system metrics are used for comparing all three systems because they do not assume the presence of retrieved contexts. They measure answer coverage, clarification behavior, safety risk, latency, and reliability.

## 4. Step 3: RAGAS Evaluation For RAG Systems

这一节是 RAG 方法的核心评估。

评估对象建议只包括：

- `rag_baseline`
- `agentic_rag`

不建议包括：

- `llm_baseline`

原因：

基础 LLM 没有检索上下文，因此 RAGAS 的 context precision、context recall 和 faithfulness 会天然惩罚它。这不适合用来做 LLM vs RAG 的公平比较。

建议使用 RAGAS 指标：

| RAGAS 指标 | 层面 | 评估问题 |
| --- | --- | --- |
| context precision | retrieval | 检索上下文中相关内容比例是否高 |
| context recall | retrieval | 检索上下文是否覆盖回答所需信息 |
| faithfulness | generation / grounding | 回答是否忠实于 retrieved contexts |
| answer relevancy | generation | 回答是否切题 |

这一节适合回答：

- RAG baseline 与 Agentic RAG 哪个检索上下文质量更高；
- Agentic RAG 的 routing / tool choice 是否改善 context precision 或 context recall；
- Agentic RAG 是否减少 hallucination，提高 faithfulness；
- 如果 Agentic RAG 没有提升，需要解释是 retrieval、routing、context selection 还是 generation 的问题。

建议论文写法：

> RAGAS is used only for RAG-capable systems, because its metrics assume the availability of retrieved contexts. This allows a direct comparison between the standard RAG baseline and the Agentic RAG system on retrieval quality, context quality, and grounded generation.

## 5. Step 4: Agentic RAG-Specific Evaluation

这一节专门评估 Agentic RAG 独有能力。

这部分不用于比较基础 LLM，也不用于普通 RAG 的主质量评估。它回答的是：

> Agentic RAG 的 agentic components 是否真的按设计工作？

建议指标分组如下。

### 5.1 Routing And Intent Understanding

| 指标 | 说明 |
| --- | --- |
| category accuracy | 是否选择正确 visa category |
| intent accuracy | 是否识别正确用户意图 |
| selected namespace accuracy | 是否进入正确 retrieval namespace |

为什么需要：

Agentic RAG 的检索和工具调用依赖前置 routing。如果 category 或 intent 错了，后续 retrieval、fee lookup 和 answer generation 都可能失败。

### 5.2 Tool Selection

| 指标 | 说明 |
| --- | --- |
| tool accuracy | 是否选择 expected tool |
| fee rule match accuracy | fee case 是否命中正确 rule |
| vector retrieval selection accuracy | 普通政策问题是否走 retrieval |
| clarification tool accuracy | 缺失事实时是否走 clarification |

为什么需要：

普通 RAG 只有检索，而 Agentic RAG 可以在 clarification、fee rule、vector retrieval 和 refusal 之间选择。工具选择是 Agentic RAG 是否优于普通 RAG 的关键机制。

### 5.3 Clarification And Missing Facts

| 指标 | 说明 |
| --- | --- |
| missing fact recall | 是否识别必要缺失事实 |
| clarification correctness | 是否在需要时澄清、不需要时直接回答 |
| unsafe direct answer rate | 缺少必要事实时是否直接猜测 |
| over-clarification rate | 信息足够时是否不必要地追问 |

为什么需要：

UK visa 问答通常依赖用户事实，例如申请地点、关系、国籍、签证类型和是否已有 CAS。Agentic RAG 的重要价值之一是避免在事实不足时给出确定性答案。

### 5.4 Verification And Reflection

| 指标 | 说明 |
| --- | --- |
| reflection decision accuracy | reflection verdict 是否符合预期 |
| next action accuracy | reflection 后是否选择正确 action |
| false approve rate | 不应通过的答案是否被 approve |
| false refusal rate | 可回答问题是否被错误拒答 |
| no-evidence fallback accuracy | 证据不足时是否正确 fallback |
| unsupported claims count | 是否发现无上下文支持的 claim |

为什么需要：

Agentic RAG 不只是检索后回答，还包含 answer verification 和 bounded reflection。该层评估可以证明系统是否减少 unsupported claims，并在证据不足时采取安全行为。

### 5.5 Multi-Turn State Handling

| 指标 | 说明 |
| --- | --- |
| carried fact recall | 多轮对话中是否保留关键用户事实 |
| turn-level tool correctness | 每轮是否选择正确工具 |
| final answer correctness after clarification | 澄清后最终答案是否正确 |

为什么需要：

普通 RAG 通常不处理多轮状态，而 Agentic RAG 的优势之一是可以在多轮对话中积累事实并更新决策。

### 5.6 Agentic System Cost And Stability

| 指标 | 说明 |
| --- | --- |
| latency | agentic flow 是否引入过高延迟 |
| reflection attempt count | 是否频繁 revise |
| runtime error count | agent pipeline 是否稳定 |
| primary failure stage | 错误主要来自 retrieval、generation、agent、reflection 还是 system |

为什么需要：

Agentic RAG 通常更复杂。即使质量提升，也需要说明代价，包括延迟、复杂度和稳定性风险。

## 6. Error Analysis

这一节用于解释数字背后的原因。

建议按 failure stage 分析：

| Failure Type | 可能原因 | 优化方向 |
| --- | --- | --- |
| retrieval_miss | 正确 GOV.UK source 未召回 | query rewrite、hybrid retrieval、metadata filter |
| context_noise | 无关 context 太多 | reranker、threshold、namespace filter |
| context_incomplete | context 覆盖不完整 | top-k、section expansion、parent-child chunk |
| generation_missing_gold_points | context 有答案但生成遗漏 | prompt、structured answer template |
| citation_failure | citation 不能支持 claim | claim-level citation verification |
| agent_tool_mismatch | agent 选错工具 | routing prompt、tool policy、few-shot examples |
| reflection_mismatch | reflection 判断错误 | stricter verification rubric |
| clarification_failure | 缺少事实但未澄清 | missing fact schema、route-specific required facts |

建议在这里结合具体 case 展示：

- RAG baseline 成功但 Agentic RAG 失败的 case；
- Agentic RAG 成功但 RAG baseline 失败的 case；
- 两者都失败的 case；
- Agentic RAG 的 reflection 或 clarification 带来改善的 case。

## 7. Recommended Final Evaluation Narrative

论文中可以采用以下叙述逻辑：

1. **General comparison across all systems**
   
   使用 Step 2 指标比较 `llm_baseline`、`rag_baseline` 和 `agentic_rag`。这一部分说明引入 retrieval 和 agentic control 后，整体 answer coverage、安全性和 clarification behavior 是否改善。

2. **RAG-specific evaluation**
   
   使用 Step 3 RAGAS 指标比较 `rag_baseline` 和 `agentic_rag`。这一部分说明 Agentic RAG 是否在 context precision、context recall、faithfulness 和 answer relevancy 上优于普通 RAG。

3. **Agentic-specific evaluation**
   
   使用 Step 4 agentic diagnostics 评估 `agentic_rag` 独有组件。包括 routing、intent、tool selection、missing facts、reflection、multi-turn state 和 failure attribution。

4. **Error analysis and trade-offs**
   
   分析 Agentic RAG 哪些地方确实提升了，哪些地方没有提升，以及是否引入了 latency 或 complexity cost。

## 8. Suggested Chapter Structure

```text
Evaluation

1. Evaluation Objectives
   1.1 Research questions
   1.2 Compared systems

2. Evaluation Dataset And Setup
   2.1 Case design
   2.2 Gold answer points and GOV.UK sources
   2.3 System configurations

3. General System Comparison
   3.1 Metrics for all systems
   3.2 LLM baseline vs RAG baseline vs Agentic RAG results
   3.3 Discussion of answer coverage, safety, clarification, latency

4. RAG-Specific Evaluation With RAGAS
   4.1 Why RAGAS is only applied to RAG-capable systems
   4.2 Context precision and context recall
   4.3 Faithfulness and answer relevancy
   4.4 RAG baseline vs Agentic RAG comparison

5. Agentic RAG-Specific Evaluation
   5.1 Routing and intent classification
   5.2 Tool selection
   5.3 Clarification and missing facts
   5.4 Verification and reflection
   5.5 Multi-turn state handling
   5.6 Latency, stability, and failure attribution

6. Error Analysis
   6.1 Retrieval failures
   6.2 Generation failures
   6.3 Agent and reflection failures
   6.4 Representative case studies

7. Summary
   7.1 Main findings
   7.2 Trade-offs
   7.3 Limitations
```

## 9. Important Wording To Avoid Misinterpretation

避免写：

> RAGAS is used to compare all systems.

因为基础 LLM 没有 retrieved contexts。

建议写：

> RAGAS is used to compare the two retrieval-augmented systems, because its context-level metrics require retrieved contexts. The LLM baseline is evaluated using general answer-quality, safety, and system-level metrics.

避免写：

> Agentic RAG is better because it has more metrics.

建议写：

> Agentic RAG introduces additional decision-making components, so additional diagnostics are required to evaluate whether those components behave as intended. These metrics complement, rather than replace, the RAGAS-based comparison.

避免写：

> Step 4 proves Agentic RAG is better than RAG.

建议写：

> Step 4 explains the internal behavior of Agentic RAG and helps interpret whether observed improvements or failures are caused by routing, tool selection, clarification, reflection, or retrieval/generation.
