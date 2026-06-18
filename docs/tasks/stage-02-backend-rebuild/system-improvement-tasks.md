# Stage 02 系统提升任务表

状态：规划中。当前不直接修改代码，先根据 `apps/backend-python/app/evaluation/results/reports/short_15/` 制定针对 RAG 与 Agentic RAG 的提升任务。

## 当前分数问题

主要参考：`short_15/evaluation_summary.json`、`case_failure_groups.json`、`ragas_gap_cases.json`。

| 系统 | 当前优势 | 当前不足 |
| --- | --- | --- |
| `rag_baseline` | RAGAS grounding 相对更好：faithfulness `0.7493`，context precision `0.8244` | answer-point recall `0.8222`，high-risk proxy rate `0.1333`，仍有 citation precision、adjacent-topic retrieval 和 unnecessary refusal 问题 |
| `agentic_rag` | 安全性更好：answer-point recall `0.8889`，high-risk proxy rate `0.0` | RAGAS grounding 明显落后：answer relevancy `0.6442`，faithfulness `0.4996`，context precision `0.7095`，context recall `0.4781` |

当前高优先级 case：

- `topic_gate_standard_visitor_not_study`
- `what_need_prove_right_to_rent`
- `appeal_visa_refusal`
- `settlement_ilr_skilled_worker`
- `ukraine_homes_for_ukraine_apply`
- `arriving_border_control_documents`
- `family_fee_ambiguous`
- `settlement_mars_no_evidence`

## 模块级提升任务

| 优先级 | 模块 | 目标指标 | 具体任务 | 验证方式 |
| --- | --- | --- | --- | --- |
| P0 | 评估诊断 | 明确每个 case 的失败原因 | 逐个读取 `ragas_gap_cases.json` 和 `case_failure_groups.json`，把失败归因标成 retrieval、citation pruning、router/tool policy、reflection false approval、prompt generation 或 evaluation handling | 形成 case-to-module 对照表，写入本文件或 `tasks.md` |
| P0 | Agentic retrieval fallback | 提升 Agentic context recall | 已补 `settle-in-the-uk` 与 `tourist-short-stay-visas` route support profile；继续检查 route namespace、alternate namespace、global lexical candidates 和 fallback 选择逻辑 | 已补 route support tests；下一步跑 `short_15_grounding_v2` |
| P0 | Citation / evidence pack | 提升 faithfulness 和 citation support | 检查 internal evidence pack 是否保留直接支撑 chunk；公开 citation 可以简洁，但 reflection 和 evaluation 必须看到直接证据 | 对比 public citations 与 internal evidence；增加 evidence-pack tests |
| P0 | Reflection Agent | 降低 false approval | 已让 Reflection 对“相邻主题证据”更严格：right-to-work 不能支撑 right-to-rent，priority-service 不能支撑 Skilled Worker ILR，Creative Worker / CoS 不能支撑 Homes for Ukraine | 已增加 false-approval 回归测试；focused tests 通过 |
| P0 | Prompt / answer finalization | 提升 answer relevancy 与 faithfulness | 已收紧 RAG prompt：先判断直接证据、禁止相邻主题生成结论、直接回答后只列 source-supported 条件；已优化 revise 模板，避免暴露内部 reflection 指令 | 已补 `test_rag_prompts.py`；下一步跑 `short_15_grounding_v2` 看 RAGAS 变化 |
| P1 | Router / intent detection | 提升 routing quality | 修正 appeal/refusal、right-to-rent、border documents、Skilled Worker ILR、Standard Visitor study 等 case 的 intent 和 route 判断 | 增加 `AgentRouter` 单元测试；观察 judge routing quality |
| P1 | Query rewrite / expansion | 提升 context recall | 为低召回 case 增加内部 retrieval query rewrite，不改变用户原问题；重点加入 GOV.UK title/section 语言 | 检查 top-k 中是否出现 gold source；运行 targeted retrieval tests |
| P1 | Reranker | 提升 context precision | 强化 direct-source boosts 和 adjacent-topic penalties，例如 right-to-rent vs right-to-work、Homes for Ukraine vs right-to-work/Creative Worker、Skilled Worker ILR vs priority service | 用 reranker 单元测试比较 direct source 分数高于 adjacent source |
| P1 | Standard RAG evidence guard | 降低 high-risk proxy | 已对 ambiguous/specific family fee、Student documents、Skilled Worker documents、Seasonal Worker horticulture、Ukraine/Homes for Ukraine、right-to-rent、appeal/refusal 增加 evidence guard 规则，避免从邻近页面生成直接答案 | Standard RAG/Agentic 共用 guard tests 已通过；PostgreSQL 可用后复查 high-risk proxy rate |
| P1 | No-evidence / clarification handling | 避免安全答案被 RAGAS 误伤 | 对 safe clarification/refusal 增加 minimal support context 或调整 final wording，避免 `family_fee_ambiguous`、`settlement_mars_no_evidence` 被 faithfulness 评为 `0.0` | 重新跑 `short_15`，观察 safe answers 的 RAGAS faithfulness |
| P2 | 文本拆分 chunking | 提升长期 retrieval recall | 设计结构感知 GOV.UK chunking：保留 HTML/Markdown heading path、列表、表格、步骤块；避免把费用表、资格条件和标题切散 | 作为单独 ingestion experiment；需要重建索引后比较 |
| P2 | Embedding 文本构造 | 提升语义检索 | 评估 embedding text 是否充分包含 title、topic、category path、section path、content type 和 URL；必要时加入 page type、heading level、ordinal path | 重新 vectorize 小样本后对比 top-k recall |
| P2 | Embedding 模型 | 提升语义匹配 | 比较当前 embedding provider 与可选模型在 GOV.UK policy retrieval 上的召回、成本、延迟和本地可用性 | 小样本 A/B；不直接替换生产默认 |
| P2 | Evaluation cases | 提升评估覆盖 | 增加 Graduate、Health and Care Worker、dependants、IHS、priority service、settlement/ILR、refusals、misleading assumptions 等 cases | dev/final case split 更新后跑 evaluation |

## 推荐执行顺序

1. 先做 P0 诊断表：把每个低分 case 映射到具体模块。
2. 先改不需要重建索引的模块：router、query rewrite、reranker、evidence pack、reflection、prompt/finalization。
3. 为每个改动补 targeted unit/integration tests。
4. 跑 focused backend tests。
5. 重新跑 `short_15`，输出为 `short_15_grounding_v2`。
6. 如果 context recall 仍明显不足，再进入 chunking、embedding text、embedding model 的 ingestion experiment。

当前评估状态：PostgreSQL 已恢复，`short_15_grounding_v2` 已能完整跑通，但过度保守的 prompt / guard 造成 RAG 与 Agentic RAG 指标回退。随后针对 faithfulness 做了第一轮修复：Agentic Skilled Worker documents 不再被改写成 CoS 定义问题；right-to-rent 证据门槛收紧；Skilled Worker documents 加入 Agentic reflection / route support 的相邻主题防护；crawler 允许 `/prove-right-to-rent` 进入下一轮 GOV.UK 抽取。

最新轻量评估：`short_15_faithfulness_fix` Step1/Step2 已完成。Agentic RAG citation precision 高于 Standard RAG，但 right-to-rent 暴露出语料缺口：当前索引缺少 gold source `https://www.gov.uk/prove-right-to-rent`，因此需要重新抽取/导入 GOV.UK 后再跑完整 RAGAS / judge。当前代码层面的修复已由 focused tests 覆盖。

## 验证命令

后端 focused tests：

```powershell
cd apps/backend-python
python -m pytest tests/test_agent_router.py tests/test_retrieval_service.py tests/test_rag_evidence_guard.py tests/test_reflection_agent.py tests/test_agent_service_reflection_loop.py
```

fast evaluation：

```powershell
python -m app.evaluation.step1_generate_system_outputs --cases app/evaluation/cases/agentic_rag_final_short_15.jsonl --output-name short_15_grounding_v2
python -m app.evaluation.step2_score_outputs --input-dir app/evaluation/results/system_outputs/short_15_grounding_v2 --output-name short_15_grounding_v2
python -m app.evaluation.step3_run_ragas_scores --input-dir app/evaluation/results/scored_outputs/short_15_grounding_v2 --output-name short_15_grounding_v2
python -m app.evaluation.step4_judge_agentic_rag --input-dir app/evaluation/results/scored_outputs/short_15_grounding_v2 --output-name short_15_grounding_v2
python -m app.evaluation.step5_build_evaluation_report --scored-dir app/evaluation/results/scored_outputs/short_15_grounding_v2 --ragas-dir app/evaluation/results/ragas_outputs/short_15_grounding_v2 --judge-dir app/evaluation/results/judge_outputs/short_15_grounding_v2 --output-name short_15_grounding_v2
```

## 提升目标

- Agentic RAG 保持 high-risk proxy rate `0.0`。
- Agentic RAG faithfulness 从 `0.4996` 明显提升。
- Agentic RAG context recall 从 `0.4781` 明显提升。
- Agentic RAG answer relevancy 从 `0.6442` 提升，同时不牺牲安全性。
- Standard RAG high-risk proxy rate 从 `0.1333` 降低。
- Standard RAG citation precision 和 no-evidence/refusal 行为更稳定。
