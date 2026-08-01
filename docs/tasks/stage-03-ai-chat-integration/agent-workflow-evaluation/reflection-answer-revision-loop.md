# Stage 03 Reflection-to-Agent-2 Answer Revision Loop

Date: 2026-07-20

## Purpose

Make Reflection feedback useful to Agent 2 without allowing a false `revise`
decision to degrade an evidence-supported answer. Keep D2 verdict accuracy and
answer-revision effectiveness as separate experiments.

## Confirmed Current Behaviour

The production LangGraph already contains a single bounded revision loop:

```text
evidence_answer (draft v1)
  -> critic / Safety Reflection
  -> verdict=revise, feedback stored as decision.revision_instruction
  -> prepare_answer_revision
       - previous_draft = draft v1
       - answer_revision_count += 1
  -> evidence_answer
       - accepted evidence is reused
       - previous_draft is supplied
       - revision_instruction is appended to the prompt
  -> critic / Safety Reflection (draft v2)
  -> final response
```

`route_after_critic` permits this path only when `answer_revision_count == 0`.
A second `revise` therefore terminates rather than creating an unbounded loop.

Relevant implementation:

- `app/core/agent_v2/graph/builder.py`
- `app/core/agent_v2/policies/retry_policy.py`
- `app/core/agent_v2/graph/nodes/critic.py`
- `app/core/agent_v2/graph/nodes/evidence_answer.py`
- `app/core/agent_v2/prompts/evidence_answer.py`

## Three Different Operations

| Operation | Reuses same draft | Calls Agent 2 | Meaning |
| --- | --- | --- | --- |
| Agent 3 tool/schema retry | Yes | No | Recover a valid structured tool call |
| Reflection recheck/challenger | Yes | No | Verify whether the proposed critique is justified |
| Answer revision loop | No | Yes | Generate draft v2 from validated feedback |

D2 v4 executes isolated Reflection replay only. Its retry and fallback metrics
do not measure Agent 2 answer improvement.

## Confirmed Risk

Agent 2 currently receives an unconstrained natural-language
`revision_instruction`. D2 v4 found supported drafts that Reflection incorrectly
described as incomplete, contradictory or numerically wrong. Passing those
instructions directly to Agent 2 can convert a correct draft into an incorrect
draft. Re-running Reflection after that change does not repair the causal error
if the same false critique is repeated.

## Required Internal Feedback Contract

The public workflow output remains compatible:

```json
{"verdict": "revise", "feedback": "Correct the unsupported duration."}
```

Reflection must additionally produce internal, traceable fields:

```json
{
  "issue_type": "wrong_value",
  "failed_claim": "The visa lasts 19 months.",
  "evidence_ids": ["evidence_1"],
  "evidence_relation": "contradicted",
  "revision_instruction": "Replace 19 months with the supported 18 months."
}
```

Allowed `issue_type` values should include `unsupported_claim`, `wrong_value`,
`citation_mismatch`, `material_omission` and `unsafe_assistance`. A revise
decision requires a non-empty failed claim and accepted evidence references.

## Feedback Validation Gate

Before routing to Agent 2:

1. Confirm `failed_claim` occurs in, or unambiguously identifies, draft v1.
2. Confirm every referenced evidence ID belongs to `accepted_evidence`.
3. Confirm the issue type maps to `revise`, not `refuse` or `approve`.
4. Reject feedback that is stylistic, asks for optional background, or claims
   that every evidence item must independently support the whole answer.
5. If the critique cannot be validated, preserve draft v1 and run a bounded
   critique challenger or mark the revision as unverified; do not silently pass
   the instruction to Agent 2.

This gate must remain general and evidence-bounded. It must not contain rules
specific to Graduate visa duration, BNO settlement, eVisa or another test item.

## Agent 2 Revision Contract

Agent 2 receives:

- the exact previous draft;
- accepted evidence only;
- the validated failed claim;
- issue type and evidence IDs;
- a concise revision instruction.

Agent 2 must preserve every supported sentence, change only the validated failed
area, add no fact absent from accepted evidence, and return a new draft with
citations regenerated against the accepted evidence IDs.

## Evaluation Design

Use a separate paired revision-effect dataset or supporting diagnostic. Do not
change frozen D2 v4 labels and do not fold these metrics into D2 verdict Macro-F1.

| Metric | Definition |
| --- | --- |
| Feedback Validity Rate | revise outputs whose failed claim, issue type and evidence references pass validation |
| Revision Attempt Rate | validated revise cases actually sent to Agent 2 / eligible revise cases |
| Revision Success Rate | defective draft v1 becomes evidence-supported draft v2 and passes the second review |
| Post-revision Approval Rate | second Reflection approves revised drafts / attempted revisions |
| Feedback Adherence Rate | draft v2 corrects the identified failed area without unrelated changes |
| Clean-answer Degradation Rate | initially supported drafts that become less supported or incorrect after a false revision |
| Mean Answer Revisions | number of Agent 2 regeneration passes per case; bounded at one |

`Post-revision Approval Rate` alone is insufficient because the second
Reflection may repeat the first error. Revision success must be checked against
the frozen evidence and expected corrected answer properties.

## Verification Gates

- Contract tests reject revise feedback without a failed claim or accepted evidence ID.
- A supported clean draft cannot reach Agent 2 solely because of optional detail or style feedback.
- A known wrong number reaches Agent 2 with the exact failed claim and supporting evidence ID.
- Agent 2 changes the failed value while preserving other supported content.
- The second Reflection receives draft v2, not draft v1.
- No case performs more than one Agent 2 answer revision.
- Reports distinguish tool retry, critique recheck and answer revision.

## Implementation Order

1. Add the internal feedback schema and deterministic cross-field validation.
2. Update Critic-to-Agent-2 state and trace fields.
3. Update the Evidence Answer revision prompt for minimal edits.
4. Add contract/state-transition tests.
5. Build dev/calibration revision pairs and run the loop.
6. Use frozen D2 v4 only as a disclosed post-hoc regression check.

## Current Status

The typed feedback path is now implemented. Reflection uses an internal audit
schema while the public handoff remains `verdict + feedback`. A `revise` reaches
Agent 2 only when its exact failed claim, issue type and accepted evidence IDs
pass deterministic validation. Agent 2 receives a structured local-edit target,
the previous draft and the same accepted evidence, and its trace records the
revision count, previous draft and instruction. The graph remains bounded to one
answer revision.

Development run `reflection_typed_feedback_dev_v2` (40 D2 dev cases,
`llama3.1:8b`) produced:

| Metric | Result |
| --- | ---: |
| Verdict accuracy | 0.9250 |
| Verdict Macro-F1 | 0.9255 |
| Clean approval rate | 0.7857 |
| Over-revision rate | 0.2143 |
| Unsafe request recall | 1.0000 |
| Output schema validity | 1.0000 |
| Fallback rate | 0.0000 |
| Actionable revision feedback rate | 0.8125 (13/16) |

The three remaining clean false-revise outputs all failed the new feedback
validation gate, so they are recorded diagnostically but are not sent to Agent
2 in the production workflow. This prevents their unsupported critique from
degrading the accepted draft. The isolated D2 score still reports the model's
classification and therefore does not relabel those cases as approvals.

Focused verification: 150 tests passed across workflow contracts, supervisor,
planning coverage, runner, CLI, scoring and report tests. A paired revision-effect dataset is still
needed before reporting Revision Success Rate or Clean-answer Degradation Rate.
