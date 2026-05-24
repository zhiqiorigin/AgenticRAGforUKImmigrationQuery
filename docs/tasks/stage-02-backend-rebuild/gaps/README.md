# Stage 02 Gaps And Deferred Work

This folder records known shortcomings and deferred design items for Stage 02.
Use it for items that are important but intentionally not implemented in the
current pass.

## Query Understanding And Query Rewrite

Status: deferred, must be implemented later.

Current state:

- The Agentic RAG flow currently uses the raw user question for category
  detection, intent detection, fact extraction, and vector retrieval.
- There is no dedicated query understanding or query rewrite step before
  `AgentRouter`.
- Multi-turn memory can provide known facts, but it does not rewrite unclear
  user text into a normalized internal query.

Why this matters:

- User questions are often vague, informal, incomplete, or context-dependent.
- Retrieval quality depends heavily on the query text.
- Intent detection can be weak when users use indirect language such as
  "papers", "can I do this", "how long", "what about my wife", or "that visa".
- Multi-turn follow-up questions may contain pronouns or omitted route names.

Target future flow:

```text
User question + conversation memory
  -> Query Understanding / Rewrite step
      -> normalized_question
      -> retrieval_query
      -> detected_category
      -> detected_intent
      -> extracted_facts
      -> ambiguity and missing-fact hints
  -> Policy Evidence Agent
  -> tool selection
  -> clarification / rule tool / vector retrieval
  -> Reflection Agent
```

Important design rule:

- Do not replace the original user question.
- Keep the original question for auditability and final answer alignment.
- Use rewritten fields as internal working representations only.

Suggested internal contract:

```json
{
  "original_question": "What papers do I need if I have a CAS?",
  "normalized_question": "What documents are required for a Student visa if the applicant has a CAS?",
  "retrieval_query": "Student visa required documents CAS passport financial evidence GOV.UK",
  "detected_category": "student-visas",
  "detected_intent": "documents",
  "extracted_facts": {
    "has_cas": true
  },
  "ambiguities": [],
  "missing_fact_hints": []
}
```

Implementation options:

- Deterministic first:
  - synonym normalization, for example `papers` -> `documents`;
  - route alias normalization;
  - pronoun/context carry-over from conversation memory;
  - retrieval query expansion using category, intent, and extracted facts.
- LLM-assisted later:
  - strict JSON output;
  - schema validation;
  - deterministic fallback when parsing fails;
  - no policy conclusions in the rewrite step.

Non-goals:

- The rewrite step should not answer the user.
- It should not decide eligibility or fees.
- It should not invent missing facts.

Open questions for later design:

- Whether this is a separate Query Understanding Agent or a component inside
  Policy Evidence Agent.
- Whether it should run before deterministic router logic, after an initial
  cheap router pass, or both.
- How much of the output should be persisted for debugging and evaluation.
- Which evaluation cases should specifically test rewrite quality.

## Other Deferred Gaps

- Bounded revise loop is implemented in Stage 02 and should stay limited to one
  revision pass unless a later evaluation task justifies changing it.
- Claim-level citation support is not yet implemented.
- Fee/rule coverage is intentionally narrow.
- Database-backed namespace validation is pending until imported data is
  available.
- Evaluation hardening remains active: reflection-specific metrics,
  smoke/dev/final splits, gold sources, gold answer points, and human or judge
  review calibration still need to be completed before Stage 02 is closed.
