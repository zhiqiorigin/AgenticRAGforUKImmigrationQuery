# Agentic RAG Evidence Control Plan

## Chosen Path

Upgrade Agent 2's retrieval and evidence-control contract before changing Agent
3 generation.

## Implemented First Step

1. Make generic evidence support stricter:
   - ignore category/topic/url metadata for fallback lexical support;
   - require distinctive overlap, not any shared token;
   - reject citations with only generic visa/application overlap.
2. Add route support profiles for known high-impact adjacent evidence:
   - eGates / UK border control versus transit pages;
   - transit intent versus Standard Visitor adjacent pages;
   - Family visa child joining parent versus unrelated dependant routes.
3. Treat change-flights/transit questions as an intent frame:
   - category becomes `arriving-in-the-uk`;
   - route id becomes `transit-visa`;
   - retrieval target uses transit-specific query text.
4. Treat eGates questions as eGates-specific retrieval, not generic border
   document retrieval.

## Next Path

After re-running `middle50_eval_1`, inspect:

- whether accepted citation count drops on the known failure cases;
- whether no-evidence/retry increases only when contexts are actually adjacent;
- whether faithfulness/context precision improve without hurting answer-point
  coverage below the target.

If metrics still do not improve, the next architecture layer should be evidence
compression: Agent 2 should pass only claim-level snippets mapped to answer
requirements, rather than whole chunks, into Agent 3.
