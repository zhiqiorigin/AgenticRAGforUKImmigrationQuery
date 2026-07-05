# Agentic Router Quality Optimization Requirements

## Goal

Improve Agentic RAG router quality for recurring evaluation failures without
expanding retrieval to unsafe global search.

## Scope

- Backend Python Agentic RAG query planning and deterministic route identity.
- Fee tool routing where broad structured fee rules caused wrong answers.
- Focused test coverage for known benchmark failure cases.

## Acceptance Criteria

- Graduate route, UK Ancestry, Skilled Worker salary, and Standard Visitor work
  restriction questions route without unnecessary clarification.
- IHS, ILR fee, and Skilled Worker dependant-vs-family fee questions use
  evidence retrieval unless a precise deterministic fee rule exists.
- Standard Visitor and covered family fee questions still use fee rules.
- Existing agent planning and domain tests continue to pass.
