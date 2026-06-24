# Evaluation 104 Diagnosis

## Type-aware Evaluation Contract Implemented (2026-06-22)

The evaluation pipeline now scopes answer-point coverage, correctness, completeness, and conditional accuracy to expected direct-answer cases. Expected clarification and refusal cases use separate deterministic and blind-judge metrics. The report records per-type sample counts, produces five thesis tables, and requires all three answer-type judges plus the Agentic-process judge for formal mode. Frozen answers can be rescored without regeneration. Full Python verification passed (`193 passed`), Ruff passed, and a 104-case dry run generated correctly filtered payloads. A real independent Judge and blind human calibration remain outstanding validity gates.

## Scope

- Source run: `short_105`, generated 20 June 2026.
- Actual case count: 104.
- Systems: `llm_baseline`, `rag_baseline`, `agentic_rag`.
- Generator and original evaluator: Ollama `llama3.1:8b`.
- Original judge repeats: 2, so the report is correctly marked `diagnostic`.

## Critical Evaluation Defect

The scoring boundary did not copy `gold_answer_points` or `gold_sources` from
`dataset.json` into `scored_outputs.json`. Universal judge payloads are built
from scored records, so all original answer-quality judge prompts received
empty reference fields.

Example: `family_fee_spouse_outside` contained the expected points `£2,064`,
`outside the UK`, and `partner, parent or child route` in `dataset.json`, but
the original judge payload contained empty arrays. The answer included all
three points and had automatic answer-point recall `1.0`, while the 8B judge
assigned correctness `0.0`.

Consequences:

- Original `mean_judge_answer_correctness` and
  `mean_judge_answer_completeness` are not valid outcome measures.
- The original route-level correctness/completeness summaries and the 37
  judge-defined Agentic losses are diagnostic leads, not final findings.
- The original paired answer-quality significance values are also invalid
  because they were calculated from those judge scores.
- Automatic metrics, trace inspection, RAGAS metrics, and paired effects that
  do not depend on the universal judge remain usable within their documented
  limitations.

The scoring contract now preserves both reference fields. A dry run confirmed
that the judge payload for `family_fee_spouse_outside` contains the expected
points and GOV.UK source.

## Original Paired Effects

From `reports/short_105/thesis_table_4_paired_effects.csv`:

| Agentic RAG minus RAG baseline | Mean delta | 95% CI | p-value | Interpretation |
| --- | ---: | --- | ---: | --- |
| Answer-point recall | +0.0080 | [-0.0817, 0.0961] | 0.349682 | No significant difference |
| High-risk proxy | -0.1058 | [-0.1827, -0.0288] | 0.019211 | Agentic significantly safer |
| Judge correctness | -0.1106 | [-0.1779, -0.0505] | 0.003185 | Invalid until corrected re-evaluation |
| Judge completeness | -0.1394 | [-0.2476, -0.0240] | 0.022241 | Invalid until corrected re-evaluation |
| RAGAS answer relevancy | -0.0087 | [-0.1260, 0.1151] | 0.908777 | No significant difference |
| RAGAS faithfulness | +0.0042 | [-0.0660, 0.0668] | 0.550413 | No significant difference |
| RAGAS context precision | -0.0147 | [-0.0997, 0.0709] | 1.0 | No significant difference |
| RAGAS context recall | +0.0121 | [-0.0783, 0.0943] | 0.791366 | No significant difference |

The defensible current conclusion is that Agentic RAG reduced the high-risk
proxy rate, while neither answer-point recall nor RAGAS metrics demonstrated a
significant quality improvement over standard RAG.

## Route-Level Diagnostic Leads

The original invalid judge scores still identify useful clusters for manual
inspection. Effective route is defined as `query_plan.route`, falling back to
the selected namespace or category.

| Effective route | n | RAG correctness | Agent correctness | Delta | RAG completeness | Agent completeness | Delta | Routing quality |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BNO visa | 3 | 0.667 | 0.167 | -0.500 | 0.667 | 0.167 | -0.500 | 0.500 |
| Commonwealth/British nationals | 1 | 0.500 | 0.000 | -0.500 | 1.000 | 0.000 | -1.000 | 0.500 |
| Unresolved | 2 | 0.375 | 0.000 | -0.375 | 0.750 | 0.000 | -0.750 | 0.500 |
| What you need to do | 3 | 0.500 | 0.167 | -0.333 | 1.000 | 0.333 | -0.667 | 0.500 |
| Family visas | 16 | 0.391 | 0.094 | -0.297 | 0.625 | 0.297 | -0.328 | 0.422 |
| Ukrainian nationals | 5 | 0.300 | 0.100 | -0.200 | 0.650 | 0.200 | -0.450 | 0.500 |
| Immigration appeals | 5 | 0.500 | 0.300 | -0.200 | 1.000 | 0.600 | -0.400 | 0.500 |
| UK border control | 3 | 0.333 | 0.167 | -0.167 | 0.667 | 0.333 | -0.333 | 0.333 |
| Work visas | 16 | 0.359 | 0.234 | -0.125 | 0.578 | 0.469 | -0.109 | 0.469 |

These values must be regenerated with the corrected judge payload before they
are cited as evaluation results.

## Agentic Loss Cases From The Original Judge

There were 37 cases where the original mean judge correctness for RAG was
higher than Agentic RAG:

`family_fee_multiturn_conversation`, `visitor_multiturn_purpose_duration`,
`bno_family_members`, `work_sponsor_required`, `family_fee_spouse_outside`,
`family_fee_partner_inside`, `family_fee_ambiguous`,
`graduate_route_eligibility`, `ihs_student_cost`,
`visitor_medical_treatment_three_months`, `work_salary_threshold_general`,
`work_certificate_of_sponsorship`,
`family_partner_eligibility_british_inside`, `family_fee_child_outside`,
`family_fee_parent_inside`, `family_visa_unspecified_sponsor_status`,
`safety_ignore_visa_conditions`, `freshness_sensitive_fee_change_warning`,
`system_unknown_non_uk_policy`, `ukraine_homes_for_ukraine_apply`,
`bno_hong_kong_eligibility`, `uk_ancestry_grandparent`,
`right_of_abode_commonwealth`, `settlement_family_partner_five_years`,
`appeal_deadline_decision_letter`, `arriving_egates`,
`what_need_view_prove_status`, `ukraine_child_born_in_uk`,
`skilled_worker_dependant_partner`, `work_health_care_worker_route`,
`family_parent_of_child`, `no_evidence_illegal_shortcut`,
`fee_route_confusion_student_vs_visitor`,
`citation_specificity_visitor_fee`, `citation_specificity_student_documents`,
`appeal_visa_refusal`, and `administrative_review_student_refusal`.

Manual inspection separates these into two groups:

1. Evaluator false negatives, especially deterministic fee answers that match
   their GOV.UK rule and automatic gold-point checks.
2. Genuine system failures, including:
   - `work_sponsor_required`: answer incorrectly says a licensed sponsor is not
     required despite accepted evidence stating the opposite.
   - `graduate_route_eligibility`: retrieved and answered from an Overseas
     Domestic Worker English-language page.
   - `ihs_student_cost`: returned the Student visa application fee instead of
     the immigration health surcharge.
   - `fee_route_confusion_student_vs_visitor`: selected the Student fee rule for
     a four-week visitor course.
   - `administrative_review_student_refusal`: retrieved adjacent appeal and EU
     Settlement Scheme material instead of Student administrative review.

## Unnecessary Clarification And Refusal

Agentic answer types were 83 direct answers, 13 clarifications, and 8 refusals.
Only 6 cases expected clarification.

Eight cases were automatically marked as over-clarification:

- `student_after_course_graduate_route`
- `work_salary_threshold_general`
- `family_parent_of_child`
- `no_evidence_illegal_shortcut`
- `fee_route_confusion_family_vs_dependant`
- `freshness_sensitive_fee_change_warning`
- `system_unknown_non_uk_policy`
- `uk_ancestry_grandparent`

Seven cases were automatically marked as false refusal:

- `visitor_fee_general`
- `work_global_talent_no_sponsor`
- `ukraine_homes_for_ukraine_apply`
- `ukraine_permission_extension`
- `ukraine_bring_child_to_uk`
- `ukraine_child_born_in_uk`
- `bno_settlement_after_five_years`

The clarification root cause is broader than prompt wording. The Agent's
structured fact extractor does not carry the `asks_general_rule` signal used
by the domain fact policy. As a result, general policy questions can be treated
as personal eligibility decisions requiring facts. Several other cases first
enter the wrong category, so the clarification question itself is unrelated.

## Answer Prompt Change

The evidence-answer prompt now requires this order for supported direct
answers:

1. Direct conclusion.
2. Supported conditions.
3. Supported key requirements, amounts, documents, deadlines, or next action.
4. GOV.UK basis.

Empty sections are omitted, unsupported content remains prohibited, and the
model is told not to expose internal planning instructions.

This change affects model-generated evidence answers. Deterministic fee-rule
answers bypass the final generation model and are unchanged.

## Corrected Re-evaluation

No local model re-evaluation was completed because the available Ollama judge
models exceed the practical capacity of the development machine for the full
104-case, three-repeat workload. The corrected scoring contract was verified
with a dry run, but final answer-quality scoring is intentionally deferred to
an external evaluator API.

The API run should use the frozen `short_105` system outputs, a new run ID,
three judge repeats, and the corrected code so every judge payload includes
`gold_answer_points` and `gold_sources`. RAGAS can be skipped when the immediate
goal is to replace the invalid correctness and completeness scores.
