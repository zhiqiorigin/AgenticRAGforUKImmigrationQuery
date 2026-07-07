# Plan

1. Add `VectorRAGService` with raw-vector retrieval and grounded generation.
2. Wire `SYSTEM_RAG_BASELINE` in evaluation to `get_vector_rag_service()`.
3. Add `hybrid_rerank_rag` as the non-agentic enhanced RAG comparator that keeps the existing hybrid retrieval and rerank service.
4. Preserve the existing output schema and RAGAS compatibility across `rag_baseline`, `hybrid_rerank_rag`, and `agentic_rag`.
5. Add focused tests for vector-only retrieval, hybrid-rerank evaluation wiring, and report defaults.
6. Run focused evaluation/RAG tests.
