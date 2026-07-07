# Analysis

Current `rag_baseline` in `app/evaluation/pipelines/system_outputs.py` calls
`get_rag_service()`. `RAGService` is not a basic vector baseline: it applies
route hints, namespace selection, query expansion, BM25 candidates, reranking,
evidence guard, and evidence selection before generation.

For evaluation, a basic vector baseline should be separate from the enhanced
retrieval service. The cleanest boundary is a new service under
`app/core/rag/vector_service.py` that:

- calls `get_embedding_service().embed_query(question)`;
- queries `DocumentChunk.embedding.cosine_distance(query_embedding)`;
- optionally filters by knowledge base and category/namespace;
- returns top-k chunks as citations;
- builds the same RAG prompt and `RAGQueryResponse` contract.

Then `SYSTEM_RAG_BASELINE` can use this service while existing `RAGService`
remains unchanged.
