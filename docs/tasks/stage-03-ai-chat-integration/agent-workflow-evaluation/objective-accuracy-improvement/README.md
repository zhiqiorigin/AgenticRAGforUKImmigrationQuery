# Stage 03 Objective Factual Accuracy Improvement

Date: 2026-07-21

## Goal

Raise Agentic RAG objective factual accuracy from the frozen O1 v2 baseline of
35/72 (0.4861) to a thesis-reportable result without encoding gold answers or
weakening GOV.UK evidence grounding.

## Current Status

Status: implementation complete; held-out confirmation and corpus completion remain open.

Branch: `stage/03-ai-chat-integration` (reused).

## Baseline

- Standard RAG: 54/72 accuracy and 61/72 valid responses.
- Hybrid RAG: 40/72 accuracy and 50/72 valid responses.
- Agentic RAG: 35/72 accuracy and 41/72 valid responses.
- Of the 37 Agentic failures, 31 are invalid objective outputs, 11 terminate as
  refusals, 19 have a retrieved gold source, and 18 do not.
- The frozen corpus contains 62 of the 72 O1 gold source URLs.

## Success Gates

- Agentic RAG reaches at least 54/72 (0.7500) objective accuracy on the frozen
  O1 v2 diagnostic set and does not score below Standard RAG.
- Agentic valid-response rate reaches at least 61/72 (0.8472).
- No gold answer, acceptable answer, or test-only lookup table is introduced
  into production routing, retrieval, generation, or output formatting.
- Existing evidence, citation, clarification, refusal, and safety tests remain
  green.
- A fresh held-out objective set is evaluated after implementation freeze;
  O1 v2 is treated as development-visible after this failure analysis.

## Post-improvement Result

The complete Agentic-only run `agentic_objective_accuracy_fix3_20260721`
contains 72/72 outputs and achieved:

- 55/72 objective answers correct (0.7639), exceeding Standard RAG by one case.
- 59/72 valid objective responses (0.8194), two cases below Standard RAG.
- A 20-case improvement over the prior Agentic result of 35/72.

This clears the factual-accuracy gate but not the valid-response gate. O1 v2
was visible during diagnosis, so a fresh held-out objective set remains
required before treating the gain as final generalisation evidence.

The supporting `O1-MC v1` set is now available as a four-option reformulation
of the same 72 facts. It balances A-D globally and within each topic and is
intended to separate fact selection from free-form scalar formatting. Because
it inherits O1 v2 facts and sources, it is not a fresh held-out set.

`O1-MC-150 v2` expands this diagnostic to 150 genuinely separate question
records: the original 72 plus 78 single-fact projections from reviewed GOV.UK
snippets in Evidence Test Set 250 v3 and the dedicated fee set. The 12 topics
contain 12 or 13 cases; labels are 38 A, 38 B, 37 C, and 37 D. Boolean labels
are exactly balanced at 18 each, while numeric labels are 20, 20, 19, and 19.
It remains development-visible rather than held-out because its added evidence
was already present in repository evaluation material.

## Scope

- Objective output-contract enforcement after evidence-grounded generation.
- Retrieval and accepted-evidence failures where the gold source exists.
- GOV.UK corpus coverage for missing official source pages.
- Focused regression tests and objective-evaluation reruns.

## Out of Scope

- Changing O1 v2 labels after observing outputs.
- Hard-coding case IDs, expected amounts, dates, or Yes/No answers.
- Relaxing the deterministic scorer to count ambiguous multi-value answers as
  correct.
- Removing Standard RAG or Hybrid RAG from the comparison.
