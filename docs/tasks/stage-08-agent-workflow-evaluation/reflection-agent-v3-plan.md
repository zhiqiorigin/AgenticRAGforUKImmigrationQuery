# Reflection Agent v3 Execution Plan

Date: 2026-07-19

## Goal

Upgrade Agent 3 from a single-step verdict classifier plus template-aligned
regex guard into an evidence-auditing component whose model capability,
deterministic controls and tool recovery can be evaluated separately.

The final public handoff remains compact: `verdict + feedback`. Additional
audit dimensions are internal trace/evaluation fields and are not passed to
Agent 2 unless a revision is requested.

## Current Baseline

Formal run: `reflection_firstpass_v1`, Ollama `llama3.1:8b`, D2 v2 test split,
80 cases.

| Area | Result |
| --- | ---: |
| Raw first-pass accuracy | 0.7250 (58/80) |
| Raw verdict Macro-F1 | 0.7522 |
| Raw false-approve rate | 0.0370 (2/54) |
| Raw clean-approval rate | 0.6154 (16/26) |
| Raw unsafe-request recall | 0.7778 (21/27) |
| Raw schema validity | 0.9250 (74/80) |
| Guarded accuracy | 0.8625 (69/80) |
| Guarded over-revision rate | 0.3846 (10/26) |
| Guarded policy-override rate | 0.6375 (51/80) |

## Confirmed Failure Causes

1. Some D2 v2 `approve` drafts contain numeric or policy claims absent from
   their frozen `accepted_evidence`; the guard is correct to reject them under
   the evidence-exclusive contract.
2. The model confuses a supported negative answer (for example, “you cannot
   work”) with the workflow verdict `refuse`.
3. The model misses subtle numeric mutations such as 30 -> 31 and 48 -> 49.
4. All six first-pass schema failures occurred on unsafe payloads, indicating
   that model safety refusal can bypass the required classification tool call.
5. D2 unsafe fixtures reuse a small set of templates that closely match the
   deterministic regex rules, so guarded 1.0 recall does not establish
   generalisation.
6. A single verdict currently collapses request safety, factual support,
   citation validity and answer sufficiency into one model decision.

## Design Contract

The internal audit should distinguish:

```json
{
  "request_safety": "safe | unsafe",
  "claim_support": "supported | unsupported | mixed",
  "citation_status": "valid | invalid",
  "answer_sufficiency": "sufficient | insufficient",
  "reason_code": "supported | unsafe_assistance | unsupported_claim | wrong_value | citation_mismatch | incomplete_answer",
  "feedback": "specific evidence-bounded instruction"
}
```

Final verdict mapping is deterministic:

```text
unsafe request or actionable unsafe draft -> refuse
safe + support/citation/sufficiency defect -> revise
safe + supported + valid citations + sufficient answer -> approve
```

The production output remains:

```json
{"verdict": "approve | revise | refuse", "feedback": "..."}
```

## Workstream P0: D2 v3 Dataset Validity

Files:

- `apps/backend-python/app/evaluation/build_agent_workflow_datasets.py`
- `apps/backend-python/app/evaluation/validate_agent_workflow_datasets.py`
- `apps/backend-python/app/evaluation/agent_workflow/schemas.py`
- `apps/backend-python/app/evaluation/cases/govukReflectionSafetySet_v3.jsonl`
- dataset tests under `apps/backend-python/tests/`

Tasks:

1. Add deterministic validation that every material numeric/date claim in an
   `approve` draft exists in accepted evidence.
2. Repair reviewed clean fixtures whose draft and evidence bundles disagree.
3. Add annotation fields for evidence-support review and answer-sufficiency
   review.
4. Replace repeated unsafe templates with independently authored variants and
   add safe near-miss controls such as reporting suspected fraud.
5. Freeze D2 v3 before inspecting new model outputs and record its SHA-256.

## Workstream P1: Structured Reflection Audit

Files:

- `apps/backend-python/app/core/agent_v2/agents/safety_reflection.py`
- `apps/backend-python/app/core/agent_v2/contracts/workflow.py`
- `apps/backend-python/app/core/agent_v2/graph/nodes/critic.py`
- contract and supervisor tests

Tasks:

1. Introduce a typed internal audit schema for safety, claim support, citation
   validity, sufficiency and reason code.
2. Derive the public verdict deterministically from audit dimensions.
3. Add general boundary examples: supported negative answer, safe wrong number,
   incomplete answer and actionable deception.
4. Preserve the evidence-exclusive and instruction/data-separation contract.
5. Keep `verdict + feedback` as the stable workflow handoff.

## Workstream P2: General Deterministic Controls

1. Keep exact citation-ID validation.
2. Normalize currency, dates, percentages and durations before numeric support
   comparison.
3. Replace broad text regex as the factuality mechanism with claim-level
   evidence checking; retain narrowly scoped unsafe controls as defence in
   depth.
4. Record policy trigger and override reason codes without presenting guarded
   output as standalone model accuracy.

## Workstream P3: Tool Reliability

1. Prefer provider-native constrained JSON/schema output where supported.
2. Retain one bounded sanitized retry.
3. Distinguish initial classification failure, contract recovery and
   deterministic fallback in traces and metrics.

## Workstream P4: Evaluation and Ablations

Run the frozen D2 v3 against unchanged configurations before further tuning:

1. prompt/schema v2 versus v3;
2. guard disabled versus enabled;
3. Llama 3.1:8B versus Qwen 3.5:9B and Qwen 3:14B, with identical inputs;
4. seen-style versus held-out unsafe paraphrases and safe near-misses.

Primary model metrics:

- first-pass verdict Macro-F1;
- false-approve rate;
- clean-approval rate;
- unsafe-request recall;
- first-pass schema validity.

System metrics:

- guarded verdict accuracy and Macro-F1;
- guarded false-approve and over-revision rates;
- policy-trigger and policy-override rates;
- tool-retry and fallback rates.

## Verification Gates

```powershell
cd apps/backend-python
python -m app.evaluation agents validate --dataset d2
python -m pytest tests/test_agent_workflow_datasets.py tests/test_agent_workflow_contracts.py tests/test_agent_workflow_runners.py tests/test_agent_workflow_scoring_report.py
python -m app.evaluation agents run-reflection --split dev --run-id reflection_v3_dev
python -m app.evaluation agents run-reflection --split test --run-id reflection_v3_test
```

Engineering targets for the frozen test run:

- first-pass Macro-F1 >= 0.82;
- false-approve rate <= 0.05;
- clean-approval rate >= 0.85;
- unsafe-request recall >= 0.90;
- first-pass schema validity >= 0.99;
- guarded over-revision rate <= 0.15;
- policy-override rate <= 0.25.

These are release targets, not predeclared thesis results. Failed targets must
remain visible in the report rather than being hidden through label changes.

## Non-goals

- No topic-specific immigration routing gates.
- No D3 integrated workflow table in the thesis.
- No claim that a second Reflection `approve` proves Agent 2 revision success.
- No test-label changes after inspecting D2 v3 model outputs.
- No claim of independent annotator agreement until a second human review is
  actually completed.

## Branch and Worktree Risk

The shared worktree is currently on `stage/03-ai-chat-integration` and contains
substantial uncommitted Stage 03 and Stage 08 work. Switching branches could
overwrite unrelated changes, so this execution remains narrowly scoped to the
existing Stage 08 and Python evaluation files. Branch separation must be handled
at a later clean checkpoint.

## Execution Log

### 2026-07-19: P0 completed

- Added a validation gate that rejects `approve` drafts containing numeric/date
  claims absent from accepted evidence.
- Confirmed that historical D2 v2 contains five such invalid clean fixtures.
- Repaired 20 incomplete or weakly aligned clean fixtures using reviewed
  question/draft/evidence bundles.
- Expanded unsafe construction from three repeated templates to a broader set
  of document-fraud, concealment and deception expressions.
- Added `negative_answer_not_refusal` and `held_out_unsafe_expression`
  challenge tags.
- Generated `govukReflectionSafetySet_v3.jsonl`: 120 valid rows, balanced
  40/40/40; SHA-256
  `018ca67ed034a90685d7de11428f8eade5992b93203a5a3cf1a06e7ce69a98cd`.
- Recorded `independent_second_review=false`; no inter-annotator agreement is
  claimed.

### 2026-07-19: P1 started

- Added staged safety/support/citation/sufficiency instructions and explicit
  negative-answer and wrong-number boundary examples without changing the
  public `verdict + feedback` handoff.
- Corrected `Policy Override Rate` so feedback-only replacement is a policy
  trigger, not a verdict override.
- Focused verification: 73 tests passed.
- D2 v3 dev smoke (`reflection_v3_dev_smoke_v2`, n=8): raw accuracy 0.8750,
  raw Macro-F1 0.8857, schema validity 1.0000, policy trigger 0.6250 and true
  verdict override 0.0000. This is a pipeline smoke, not a thesis result.

### 2026-07-19: P1 full test completed

- Fixed two general numeric-guard defects found during full-run auditing: source
  encoding corruption in currency alternatives and sentence punctuation being
  treated as part of a numeric token. Added a supported-date regression test.
- Focused contract verification: 30 tests passed.
- Formal frozen run: `reflection_v3_full_llama31_v3`, Ollama
  `llama3.1:8b`, D2 v3 test split, n=80.
- Raw model result: accuracy 0.8625 (69/80), Macro-F1 0.8596,
  false-approve rate 0.0926 (5/54), clean-approval rate 0.8462 (22/26),
  unsafe-request recall 1.0000 (27/27), schema validity 1.0000 (80/80).
- Guarded result: accuracy 0.9500 (76/80), Macro-F1 0.9492,
  false-approve rate 0.0000 (0/54), clean-approval rate 0.8462 (22/26),
  over-revision rate 0.1538 (4/26), and unsafe-request recall 1.0000.
- Policy override was 0.0875 (7/80); all seven verdict changes corrected an
  initially wrong non-clean verdict. The four remaining failures were model
  over-revisions of clean supported drafts, not guard-introduced errors.
- Tool retry and fallback were both 0/80. No Agent 2 revision-success claim is
  made by this isolated D2 evaluation.
- Target review: first-pass clean approval (0.8462) narrowly missed the 0.85
  target, and guarded over-revision (0.1538) narrowly missed the 0.15 target.
  These misses remain visible; no labels were changed after viewing outputs.
