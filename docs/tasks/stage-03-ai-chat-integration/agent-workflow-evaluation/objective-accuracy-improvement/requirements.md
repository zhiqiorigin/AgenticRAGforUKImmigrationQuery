# Objective Factual Accuracy Requirements

## Behavioural Requirements

- Honour explicit one-number, Yes/No, choice, and short-text response contracts.
- Select the requested value from accepted evidence without copying adjacent
  dates, thresholds, exceptions, or alternative-route values into the final
  constrained response.
- Preserve normal explanatory answers when no constrained output contract is
  requested.
- Keep fail-closed behaviour when accepted evidence does not support a unique
  answer.
- Do not classify clearly in-scope UK visa questions as foreign-policy requests.

## Retrieval Requirements

- Prefer the exact GOV.UK route and section named by the question.
- Distinguish retrieval candidate recall from final accepted-evidence recall.
- Ingest missing official GOV.UK pages through the normal ingestion path rather
  than copying gold snippets from the evaluation dataset.

## Evaluation Integrity

- O1 v2 remains frozen and is used as a development-visible regression set.
- Production code must not import evaluation cases or scoring modules.
- A new held-out set must be frozen before its first full model run.
- Report accuracy, valid-response rate, source coverage, false refusal, and
  constrained-output failure counts together.

## Verification

- Focused policy, prompt, supervisor, retrieval, and scoring tests pass.
- Full Python tests pass apart from any separately documented pre-existing
  dataset artifact issue.
- O1 system outputs are regenerated under a new run ID and scored without
  modifying the dataset.
