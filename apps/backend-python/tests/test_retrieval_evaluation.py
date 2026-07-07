from types import SimpleNamespace

from app.evaluation.core.retrieval_eval import (
    RetrievalCandidate,
    candidates_from_hybrid_trace,
    ndcg_at_k,
    recall_at_k,
    reciprocal_rank,
    retrieval_metrics,
)


def test_retrieval_metrics_score_source_level_matches():
    sources = [
        SimpleNamespace(url="https://www.gov.uk/student-visa", title="Student visa", supporting_snippet="course offer"),
        SimpleNamespace(url="https://www.gov.uk/student-visa/documents-you-must-provide", title="Documents", supporting_snippet="CAS"),
    ]
    candidates = [
        RetrievalCandidate(
            chunk_id="wrong",
            title="Graduate visa",
            url="https://www.gov.uk/graduate-visa",
            content="Graduate route.",
            rank=1,
        ),
        RetrievalCandidate(
            chunk_id="student",
            title="Student visa",
            url="https://www.gov.uk/student-visa",
            content="You need a course offer.",
            rank=2,
        ),
    ]

    metrics = retrieval_metrics(candidates=candidates, relevant_sources=sources)

    assert metrics["recall_at_5"] == 0.5
    assert metrics["recall_at_10"] == 0.5
    assert metrics["mrr"] == 0.5
    assert metrics["hit_rate_at_10"] == 1.0
    assert ndcg_at_k(candidates=candidates, relevant_sources=sources, k=10) > 0
    assert recall_at_k(candidates=[], relevant_sources=sources, k=5) == 0.0
    assert reciprocal_rank(candidates=[], relevant_sources=sources) == 0.0


def test_hybrid_trace_candidates_expose_evaluation_stages():
    trace = {
        "vector_candidates": [
            {"chunk_id": "v1", "title": "Vector", "url": "https://www.gov.uk/v", "content": "vector"}
        ],
        "bm25_candidates": [
            {"chunk_id": "b1", "title": "BM25", "url": "https://www.gov.uk/b", "content": "bm25"}
        ],
        "reranked_candidates": [
            {"chunk_id": "b1", "title": "BM25", "url": "https://www.gov.uk/b", "content": "bm25", "score": 2.0},
            {"chunk_id": "v1", "title": "Vector", "url": "https://www.gov.uk/v", "content": "vector", "score": 1.0},
        ],
        "selected_candidate_ids": ["b1"],
    }

    stages = candidates_from_hybrid_trace(trace, top_k=10)

    assert [item.chunk_id for item in stages["vector_candidates"]] == ["v1"]
    assert [item.chunk_id for item in stages["bm25_candidates"]] == ["b1"]
    assert [item.chunk_id for item in stages["merged_candidates"]] == ["v1", "b1"]
    assert [item.chunk_id for item in stages["reranked_top_k"]] == ["b1", "v1"]
    assert [item.chunk_id for item in stages["retrieval_selected"]] == ["b1"]

