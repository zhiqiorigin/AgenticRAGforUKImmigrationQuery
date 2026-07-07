# Requirements

Add a standard RAG baseline for evaluation that uses basic vector matching.

- The standard evaluation RAG should not use BM25, query expansion, route hints,
  reranking, evidence guard, or agentic retrieval.
- Retrieval should embed the raw user question and rank `DocumentChunk` rows by
  vector cosine distance.
- It should reuse the existing RAG prompt, citation shape, and evaluation record
  contract.
- Existing product RAG service should remain available.
- Evaluation tests should verify that `rag_baseline` uses the basic vector RAG.
