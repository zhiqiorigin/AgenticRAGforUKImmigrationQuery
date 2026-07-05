# Agentic RAG Architecture Analysis

## Evaluation Evidence

Latest inspected report:
`apps/backend-python/app/evaluation/results/reports/middle50_eval_1/evaluation_summary.json`.

Agentic RAG is already useful on broad answer success:

- `mean_answer_point_coverage`: `0.7538`
- `high_risk_proxy_rate`: `0.06`
- `response_type_accuracy`: `0.92`

But the retrieval-grounding metrics are weak and not materially better than
standard RAG:

- Agentic RAG faithfulness: `0.5555`
- Standard RAG faithfulness: `0.5475`
- Agentic RAG context precision: `0.5281`
- Standard RAG context precision: `0.497`
- Agentic RAG context recall: `0.5489`
- Standard RAG context recall: `0.5265`

This pattern means the multi-agent layer improves task completion and safety,
but it does not yet strongly improve evidence quality.

## Architecture Problem

The current graph has the right high-level shape:

`scope_decision -> query_understanding -> tool_dispatch/tool_execution -> evidence_review -> evidence_answer -> critic`

The weakness is inside Agent 2's retrieval/evidence boundary:

1. `QueryUnderstandingNode` still sometimes frames user intent by literal route
   terms rather than task intent. Example: changing flights was treated as a
   Standard Visitor question instead of transit.
2. `RouteIntentSupportRegistry.classify` accepted evidence when there was any
   lexical overlap between the question/answer point and a citation.
3. Because GOV.UK visa pages share many generic terms, this allowed adjacent
   routes into the accepted evidence pack.
4. The answer agent then had to synthesize from a noisy evidence pack. Prompt
   changes cannot reliably fix that because the prompt receives already-approved
   evidence.

Concrete examples from `middle50_eval_1`:

- `family_child_join_parent`: accepted Sportsperson, Turkish Worker, Innovator
  Founder, and Minister of Religion dependant pages for a Family visa child
  question.
- `arriving_egates`: retrieved and accepted transit pages for an eGates question.
- `visitor_transit_vs_standard_visitor`: retrieved Standard Visitor paid
  engagement / extension pages for a changing-flights question.

## Design Reference

This upgrade follows the same practical idea used by corrective and
self-reflective RAG designs:

- CRAG: evaluate retrieval quality before generation and trigger corrective
  retrieval when documents are weak.
- Self-RAG: make retrieval/use/critique decisions explicit rather than blindly
  stuffing fixed top-k context into generation.

In this codebase, the corresponding production boundary is deterministic:
`QueryPlan/RetrievalPlan -> RouteIntentSupportRegistry -> EvidenceReviewPolicy`.

## Inference

The next likely improvement is not another answer-format prompt change. It is
making accepted evidence more selective before Agent 3 generation. That should
primarily affect:

- RAGAS context precision: less adjacent-route context.
- RAGAS faithfulness: fewer unsupported synthesis opportunities.
- No-evidence handling: more retries/refusals when evidence is genuinely weak.
