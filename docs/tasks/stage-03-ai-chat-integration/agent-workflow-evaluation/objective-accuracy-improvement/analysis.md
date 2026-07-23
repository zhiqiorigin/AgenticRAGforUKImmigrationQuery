# Objective Factual Accuracy Analysis

## Files Inspected

- `app/evaluation/results/chapter5/objective_4systems_v2_llama31/`
- `app/evaluation/core/systems.py`
- `app/evaluation/core/scoring.py`
- `app/core/agent_v2/graph/nodes/evidence_answer.py`
- `app/core/agent_v2/graph/nodes/final_response.py`
- `app/core/agent_v2/policies/final_answer_self_check.py`
- O1 v2 cases and prior Stage 03 result notes.

## Baseline Failure Taxonomy

Agentic RAG has 37 incorrect O1 cases:

- 31 produce an invalid machine-scorable response.
- 11 terminate as refusal/no-evidence responses.
- 19 failures have full gold-source retrieval coverage, indicating that answer
  selection, accepted-evidence selection, reflection, or output formatting is
  the dominant cause.
- 18 failures have zero gold-source coverage, indicating routing, retrieval, or
  corpus coverage failures.
- Several grounded answers begin with the correct requested value but become
  invalid because they also repeat dates, ages, exception thresholds, or other
  numbers. Examples include Graduate duration, Child Student work hours,
  administrative-review deadlines, UPE duration, and ILR timing.
- One family-route question is incorrectly rejected by scope policy.

## Root Causes

1. The evaluation passes a typed output instruction into Agentic RAG, but the
   graph has no final typed output-contract boundary. Evidence generation,
   revision, and deterministic fee extraction can add multiple values after the
   requested answer.
2. Query-specific evidence can be present in retrieval candidates without being
   selected as the decisive answer evidence.
3. Route identity is absent for many objective questions, increasing adjacent
   route contamination.
4. Ten official gold-source URLs are missing from the frozen corpus snapshot.
5. The evidence guard can convert answerable objective questions into cautious
   refusals even when the required source was retrieved.

## Evaluation Risk

O1 v2 outputs have now been inspected in detail. Improvements may use general
failure classes, but O1 v2 can no longer serve as an untouched final test set.
A new held-out objective set is required for the final dissertation claim.

## 150-case Agentic Retrieval Audit (2026-07-21)

- Controlled Agentic run: 104/150 gold-source hits (69.33%).
- Controlled Hybrid run: 131/150 gold-source hits (87.33%).
- Hybrid hits 28 sources that Agentic misses; only one miss is unique to Hybrid.
- Agentic sends the displayed A-D option block into route planning, rewriting,
  semantic search, and lexical search. Distractor values therefore become search
  terms and displace the question's source page.
- The simplified Agentic planner disables bounded global fallback even when its
  model-selected topic namespace is uncertain. Hybrid retrieval is not subject
  to that restriction.
- Eight Agentic-only misses terminate before retrieval because UKVI, UPE, HPI,
  section 3C, legacy-route, and right-to-work wording is rejected by scope.
- Eighteen misses are shared with Hybrid and remain corpus/gold-source alignment
  candidates rather than Agentic orchestration defects.
- The Agentic final trace previously discarded every candidate not accepted by
  evidence review. Consequently `source_hit_rate_at_k` measured accepted-source
  coverage rather than candidate recall. Complete candidate traces and a
  separate accepted-gold-source metric are required for valid attribution.

## Retrieval Fix Result (150 cases)

- Raw gold-source candidate recall: 124/150 (82.67%).
- Accepted gold-source coverage: 121/150 (80.67%).
- The comparable pre-fix accepted-source signal was 104/150 (69.33%): 17
  additional cases now accept a gold source, a gain of 11.34 percentage points.
- Automatic objective accuracy increased from 87/150 (58.00%) to 100/150
  (66.67%); valid response rate increased from 70.00% to 78.00%.
- Hybrid candidate recall remains higher at 131/150 (87.33%). Agentic therefore
  retains a seven-case candidate-recall gap after the generic fixes.
- Strict output format decreased from 36.67% to 33.33%; retrieval recovery does
  not solve the separate final-output contract problem.
- All 150 runs completed without runtime or frozen-output contract errors.

## Post-retrieval Answer Audit

- 32 incorrect cases already accept a gold source.
- 21 of those are unparseable prose responses, many of which state the correct
  Yes/No proposition but do not return an A-D label.
- 11 return a strict but incorrect `A`. In representative traces, the draft
  begins with `A` while its following grounded sentence states the correct
  numeric value or affirmative/negative proposition for another option.
- The final choice boundary currently trusts the leading label and ignores the
  grounded body. It should derive the label from a unique option value or clear
  Yes/No semantics first, using the model label only as a fallback.

## Agentic Cost and Latency Audit

The retrieval-fixed 150-case run averages 5,763.59 recorded tokens and 4,590 ms
per case. Recorded input tokens average 5,563.65, compared with only 29.84
visible output tokens, so repeated prompt/context ingestion is the dominant
cost rather than answer length.

- In-scope cases normally execute model route selection, evidence answer
  generation, and full safety reflection.
- Canonical route resolution already produces the same topic as model planning
  for all 86/150 dataset questions resolved by the data-owned registry. Sending
  the full 12-directory ownership catalogue for those cases is redundant.
- Evidence answer and reflection each read substantially the same accepted
  evidence. For a grounded response that can be deterministically reduced to a
  single requested label/value, the returned surface contains no explanatory
  claims for a second model to audit.
- 22 additional answer/reflection executions are caused by revision cycles.
- Query-planning model usage was previously omitted from node token totals
  because its tool-call messages were discarded before tracing. This made the
  recorded baseline an underestimate.

The safe optimization boundary is policy-first planning plus deterministic
verification only for explicit constrained-output contracts. Open-ended
answers, unsafe requests, evidence failures, ambiguous normalization, and
unresolved routes retain their model stages.

## Final Accuracy and Efficiency Result

Independent run `objective_mc_150_agentic_accuracy_efficiency_final_20260721`:

- Objective accuracy: 126/150 (84.00%), up from 100/150 (66.67%).
- Valid response rate: 92.67%; strict A-D format: 92.00%.
- Candidate and accepted gold-source coverage are unchanged at 82.67% and
  80.67%, so the workflow reduction did not reduce retrieval coverage.
- Mean latency: 1,905.76 ms versus 4,590.32 ms (-58.48%).
- Median latency: 1,698.0 ms versus 3,592.5 ms (-52.73%).
- P95 latency: 3,972 ms versus 7,777 ms (-48.93%).
- Mean recorded tokens: 3,020.17 versus 5,763.59 (-47.60%).
- Mean model calls: 1.53 versus 2.97 (-48.43%).
- 81/150 cases use zero or one model call; only six require three or more.
- All 150 cases complete without runtime errors.

At this intermediate stage, Hybrid Rerank RAG remained four correct answers
ahead at 130/150 (86.67%). The subsequent evidence-bounded choice run below
supersedes that comparison.

## Evidence-bounded Choice Result

Independent run `objective_mc_150_agentic_evidence_choice_final_20260721`
extends the existing constrained-fact policy to choice contracts. It maps a
unique evidence-supported numeric or boolean value to the displayed option
label and otherwise fails open to normal answer generation.

- Objective accuracy: 134/150 (89.33%), exceeding Hybrid Rerank RAG's
  130/150 (86.67%) by four cases.
- Valid response rate: 96.00%; strict A-D format: 94.00%.
- Candidate and accepted gold-source coverage remain 82.67% and 80.67%.
- Mean latency: 1,912.71 ms; median: 1,537 ms; P95: 3,970 ms.
- Mean recorded tokens: 2,735.25; mean model calls: 1.407.
- Relative to the retrieval-fixed Agentic baseline, mean tokens fall 52.54%,
  model calls fall 52.67%, and mean latency falls 58.33%.
- 91/150 cases now require at most one model call; only five require three or
  more. All 150 complete without runtime errors.
- Trace replay identifies 22 evidence-direct decisions, all 22 matching gold;
  heading context prevents inside/outside guidance from being conflated.

Only two of the remaining 16 errors accept a gold source. Further gains should
therefore focus on the 12 no-candidate and two candidate-not-accepted failures,
especially ETA, customs allowances, and sparse/incorrect corpus chunks.
