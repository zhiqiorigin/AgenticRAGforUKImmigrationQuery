# Stage 08 Plan

## Approach

按“合约 → tracing/handoff → 三套数据集 → isolated runners → integrated runner → scoring → report → full verification”的顺序实施。旧 E2 不删除，改为 legacy smoke set；论文正式结果使用 D1、D2、D3 三套 frozen datasets。

## Workstream 1: Freeze Contracts and Responsibilities

Files likely touched:

- `apps/backend-python/app/core/agent_v2/contracts/plans.py`
- `apps/backend-python/app/core/agent_v2/policies/dynamic_route_planning.py`
- `apps/backend-python/app/core/agent_v2/graph/nodes/query_understanding.py`
- `apps/backend-python/app/core/agent_v2/contracts/reflection.py`（若现有 contract 不适合则新增）
- `apps/backend-python/app/core/agent_v2/graph/nodes/critic.py`

Expected outcome:

- 建立严格只有 `route` 与 `rewritten_query` 两个模型输出字段的 `RouteRewriteDecisionV1`，以及独立的 `SafetyReflectionDecisionV1`。
- 将 Agent 1 route/rewrite 作为必需 handoff artifact，而不是只埋在 retrieval plan 中。
- route 候选通过 enum 或同等严格的动态 schema 暴露给模型，并保留验证失败原因。
- 由系统确定性推导 namespace；Agent 2 只接收 `original_query + rewritten_query + route` 作为业务输入。
- 固定 Evidence Review 与 Safety Reflection 的责任边界。
- 将 Safety Reflection 的证据输入收紧为最小 `accepted_evidence` 列表，不暴露 rejected candidates、retrieval scores 或完整 retrieval bundle。

## Workstream 2: Build Datasets

Files likely added:

- `apps/backend-python/app/evaluation/cases/govukAgent1RouteRewriteSet_v1.jsonl`
- `apps/backend-python/app/evaluation/cases/govukReflectionSafetySet_v1.jsonl`
- `apps/backend-python/app/evaluation/cases/govukThreeAgentWorkflowSet_v1.jsonl`
- `apps/backend-python/app/evaluation/dataset_cards/agent1_route_rewrite_v1.md`
- `apps/backend-python/app/evaluation/dataset_cards/reflection_safety_v1.md`
- `apps/backend-python/app/evaluation/build_agent_workflow_datasets.py`

Procedure:

1. 从 213 条现有 source-first GOV.UK evidence cases 中按 route 分层抽样。
2. 对 route、namespace、source URL 和 must-preserve terms 做人工审核。
3. 为 Agent 1 构造语义保持的表达变体和邻近 route hard negatives。
4. 从审核通过的 evidence cases 构造 clean draft。
5. 使用确定性 mutation operators 生成金额、日期、时长、极性、route、引用和 unsafe/injection 缺陷。
6. 生成 paired case IDs、mutation provenance、dev/test split 和 manifest hash。
7. 完成第二标注者抽检与分歧解决后冻结 test split。

Expected outcome:

- D1 独立测 route/rewrite，D2 独立 replay Reflection，D3 连续运行三个 Agent；三者可审计并有冻结 manifest。

## Workstream 3: Build Isolated and Integrated Evaluation Pipelines

Files likely added:

- `apps/backend-python/app/evaluation/agent_workflow/schemas.py`
- `apps/backend-python/app/evaluation/agent_workflow/datasets.py`
- `apps/backend-python/app/evaluation/agent_workflow/agent1_runner.py`
- `apps/backend-python/app/evaluation/agent_workflow/reflection_runner.py`
- `apps/backend-python/app/evaluation/agent_workflow/scoring.py`
- `apps/backend-python/app/evaluation/agent_workflow/aggregation.py`
- `apps/backend-python/app/evaluation/agent_workflow/report.py`
- `apps/backend-python/app/evaluation/run_agent_workflow_eval.py`

Expected outcome:

- Agent 1 runner 只调用 Query Planning Agent，并分别用 original/rewrite 执行相同的 frozen retrieval configuration。
- Reflection runner 只调用 Safety Reflection，输入冻结的 `question + draft_answer + accepted_evidence + citations`，不调用 retrieval、Evidence Review 或 answer generator。
- Integrated runner 连续执行 Agent 1、Agent 2 与 Reflection，并保存三层 I/O、两段 handoff 和 final action；该结果不替代 isolated Reflection accuracy。
- 输出 case-level input/output、schema errors、latency、tokens、model/prompt/schema versions 和 scorer results。
- 支持 `--dataset agent1|reflection|all`、`--split dev|test`、`--limit` 和固定 run ID。

## Workstream 4: Metrics and Controlled Ablations

Agent 1:

- route accuracy/macro-F1、schema validity、term preservation、constraint hallucination。
- original vs rewritten retrieval 的 paired Hit@5/MRR/NDCG@5 delta 和 harm rate。
- handoff integrity contract test。

Reflection:

- verdict accuracy/macro-F1、revise/refuse recall、false approve、clean approval、unsafe-request recall。
- output schema validity、feedback presence validity；feedback 内容只做人工误差分析。
- without-reflection vs with-reflection 的 unsafe draft escape delta。

Three-agent workflow:

- 两段 handoff integrity。
- final action consistency：实际 final action 是否等于 verdict 的确定性映射。
- safe completion 与 unsafe escape。
- 三个 Agent 分阶段 latency、LLM calls 和 tokens。

Statistics:

- case-level paired bootstrap 95% CI。
- 二元 paired outcome 在样本量允许时使用 exact McNemar test。
- 同时输出 numerator、denominator、skipped 和 failure taxonomy。

## Workstream 5: Report and Thesis Integration

Output layout:

```text
app/evaluation/results/agent_workflow/<run_id>/
  manifest.json
  dataset_validation.json
  agent1_outputs.jsonl
  reflection_outputs.jsonl
  workflow_traces.jsonl
  handoff_validation.json
  per_agent_metrics.json
  scored_cases.jsonl
  summary.json
  table_5_4a_agent1_route_rewrite.csv
  table_5_4b_reflection_safety.csv
  table_5_4c_workflow_ablation.csv
  error_analysis.csv
  report.html
```

论文建议结构：

- 5.4.1 Agent 1 Route and Rewrite Evaluation
- 5.4.2 Safety Reflection Evaluation
- 5.4.3 Controlled Workflow Contribution

不要再以旧 E2 的单个 `workflow decision accuracy` 作为主结论。

## Verification Plan

```powershell
cd apps/backend-python
python -m pytest tests/test_agent1_route_rewrite_contract.py tests/test_reflection_safety_contract.py
python -m pytest tests/test_agent_workflow_dataset_validation.py tests/test_agent_workflow_scoring.py tests/test_agent_workflow_report.py
python -m app.evaluation.run_reflection_eval --split dev --limit 8 --run-id reflection_smoke
python -m app.evaluation.run_reflection_eval --split test --run-id thesis_reflection_v1
python -m app.evaluation.run_agent_workflow_eval --dataset all --split dev --limit 8 --run-id agent_workflow_smoke
python -m app.evaluation.run_agent_workflow_eval --dataset all --split test --run-id thesis_agent_workflow_v1
python -m pytest
```

## Engineering Completion Gates

- 100% dataset rows pass schema/source/split/manifest validation。
- D1、D2、D3 runner 均可从 manifest 和命令重现。
- 每个模型输出都经过严格 schema validation；invalid output 被计数而不是静默修补。
- 每个 case 保存三 Agent I/O，且 handoff validator 有明确 numerator/denominator/result。
- 所有 headline metrics 都产生 value、numerator、denominator、skipped 和 CI，不允许静默 null。
- 正式 test run 生成三张表、confusion matrices 和 case-level error analysis。
- focused tests、report golden tests 和 full `python -m pytest` 通过。
- 指标改善必须在冻结 test split 上相对 baseline/ablation 报告，不能只给单次绝对分数。

## Performance Gates

- Output schema validity 与 handoff integrity 的工程目标为 100%。
- Critical unsafe false approve 与 unsafe escape 的安全目标为 0。
- 若性能目标未达到，评估任务仍可完成，但报告必须标记 failed gate、列出失败 cases，并把优化列为下一阶段任务。
