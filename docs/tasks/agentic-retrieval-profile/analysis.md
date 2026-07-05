# Agentic Retrieval Profile Analysis

## Existing Shape

Agent V2 already works as a three-step collaboration:

- query planning / understanding;
- tool-backed retrieval and evidence review;
- answer drafting and critique.

`QueryUnderstandingNode` produces `QueryPlan`, `RetrievalPlan`, route and
namespace boundaries, query rewrites, and retrieval targets. `RetrievalService`
then executes a fixed hybrid retrieval and deterministic reranking strategy.

## Gap

Hybrid retrieval behavior was fixed across query types. That means broad
semantic overview questions, exact policy questions, fee/deadline questions,
and retry passes all used the same vector/BM25/reranking balance.

## Design Choice

Add `RetrievalProfile` as a bounded execution contract. The first planning node
selects one of a small number of profiles such as `semantic_overview`,
`route_constrained`, `fee_or_deadline`, or `retry_precision`. Retrieval then
uses those values to tune candidate limits and ranking weights.

This keeps the planning agent focused on "how should we search?" without
letting the model invent arbitrary scoring weights.
