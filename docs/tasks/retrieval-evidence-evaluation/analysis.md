# Retrieval And Evidence Evaluation Analysis

The current Chapter 5 table reports final answer and final citation quality.
Dense Vector RAG exposes top-10 citations directly, while Hybrid RAG reranks and
selects a smaller final evidence set. This makes the answer-level table useful
for product output quality, but insufficient for retrieval-method comparison.

`RetrievalService.search_with_trace()` already exposes vector candidates, BM25
candidates, reranked candidates, and selected candidate ids. `RAGService` calls
`search()` and drops that trace, so frozen outputs cannot diagnose where Hybrid
lost gold evidence.

The evaluation layer needs a retrieval-only artifact independent of answer
generation. It should use dataset `retrieval_relevant_sources` or `gold_sources`
and compute source-level Recall@k, MRR, nDCG, and hit rate.

