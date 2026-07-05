import json

from app.evaluation.pipelines.retrieval_metrics import score_retrieval
from app.evaluation.pipelines.retrieval_strategies import (
    candidates_from_agentic_record,
    candidates_by_strategy,
    reciprocal_rank_fusion,
)
from app.evaluation.pipelines.retrieval_writers import (
    retrieval_tables_markdown,
    summarize_retrieval_records,
    summarize_strategy_differentiation,
    write_retrieval_outputs,
)
from app.evaluation.pipelines.system_outputs import GoldSource


def test_score_retrieval_computes_hit_recall_mrr_and_ndcg():
    candidates = [
        {"chunk_id": "noise", "url": "https://www.gov.uk/noise", "title": "Noise"},
        {"chunk_id": "right", "url": "https://www.gov.uk/skilled-worker-visa", "title": "Skilled Worker visa"},
        {"chunk_id": "other", "url": "https://www.gov.uk/other", "title": "Other"},
    ]
    gold_sources = [GoldSource(url="https://www.gov.uk/skilled-worker-visa/")]

    metrics = score_retrieval(
        candidates=candidates,
        gold_sources=gold_sources,
        hit_k=5,
        recall_k=5,
        mrr_k=10,
        ndcg_k=10,
    )

    assert metrics["gold_source_count"] == 1
    assert metrics["retrieval_relevant_source_count"] == 1
    assert metrics["precision_label_source"] == "gold_sources_sparse"
    assert metrics["precision_at_5"] == 0.2
    assert metrics["precision_at_10"] == 0.1
    assert metrics["hit_at_5"] == 1.0
    assert metrics["recall_at_5"] == 1.0
    assert metrics["recall_at_10"] == 1.0
    assert metrics["mrr_at_10"] == 0.5
    assert 0 < metrics["ndcg_at_10"] < 1


def test_score_retrieval_uses_url_before_title_to_avoid_false_match():
    candidates = [
        {
            "chunk_id": "wrong-page",
            "url": "https://www.gov.uk/standard-visitor",
            "title": "Eligibility",
        }
    ]
    gold_sources = [GoldSource(url="https://www.gov.uk/skilled-worker-visa", title="Eligibility")]

    metrics = score_retrieval(candidates=candidates, gold_sources=gold_sources)

    assert metrics["hit_at_5"] == 0.0
    assert metrics["precision_at_5"] == 0.0
    assert metrics["precision_at_10"] == 0.0
    assert metrics["recall_at_5"] == 0.0
    assert metrics["recall_at_10"] == 0.0
    assert metrics["mrr_at_10"] == 0.0
    assert metrics["ndcg_at_10"] == 0.0


def test_score_retrieval_does_not_double_count_same_gold_source_for_ndcg():
    candidates = [
        {"chunk_id": "one", "url": "https://www.gov.uk/skilled-worker-visa", "title": "Skilled Worker visa"},
        {"chunk_id": "two", "url": "https://www.gov.uk/skilled-worker-visa", "title": "Skilled Worker visa"},
        {"chunk_id": "three", "url": "https://www.gov.uk/skilled-worker-visa", "title": "Skilled Worker visa"},
    ]
    gold_sources = [GoldSource(url="https://www.gov.uk/skilled-worker-visa")]

    metrics = score_retrieval(candidates=candidates, gold_sources=gold_sources)

    assert metrics["hit_at_5"] == 1.0
    assert metrics["precision_at_5"] == 0.2
    assert metrics["precision_at_10"] == 0.1
    assert metrics["recall_at_5"] == 1.0
    assert metrics["recall_at_10"] == 1.0
    assert metrics["mrr_at_10"] == 1.0
    assert metrics["ndcg_at_10"] == 1.0


def test_score_retrieval_can_use_broader_retrieval_relevant_sources_for_precision():
    candidates = [
        {"chunk_id": "main", "url": "https://www.gov.uk/skilled-worker-visa", "title": "Skilled Worker visa"},
        {"chunk_id": "fees", "url": "https://www.gov.uk/skilled-worker-visa/how-much-it-costs", "title": "Fees"},
        {"chunk_id": "docs", "url": "https://www.gov.uk/skilled-worker-visa/documents-you-must-provide", "title": "Documents"},
        {"chunk_id": "noise", "url": "https://www.gov.uk/noise", "title": "Noise"},
        {"chunk_id": "other", "url": "https://www.gov.uk/other", "title": "Other"},
    ]
    gold_sources = [GoldSource(url="https://www.gov.uk/skilled-worker-visa")]
    retrieval_relevant_sources = [
        GoldSource(url="https://www.gov.uk/skilled-worker-visa"),
        GoldSource(url="https://www.gov.uk/skilled-worker-visa/how-much-it-costs"),
        GoldSource(url="https://www.gov.uk/skilled-worker-visa/documents-you-must-provide"),
    ]

    metrics = score_retrieval(
        candidates=candidates,
        gold_sources=gold_sources,
        retrieval_relevant_sources=retrieval_relevant_sources,
    )

    assert metrics["precision_label_source"] == "retrieval_relevant_sources"
    assert metrics["retrieval_relevant_source_count"] == 3
    assert metrics["precision_at_5"] == 0.6
    assert metrics["hit_at_5"] == 1.0
    assert metrics["recall_at_5"] == 1.0


def test_reciprocal_rank_fusion_combines_dense_and_bm25_candidates():
    fused = reciprocal_rank_fusion(
        dense=[
            {"chunk_id": "dense-only", "url": "https://www.gov.uk/dense", "rank": 1},
            {"chunk_id": "shared", "url": "https://www.gov.uk/shared", "rank": 2},
        ],
        bm25=[
            {"chunk_id": "shared", "url": "https://www.gov.uk/shared", "rank": 1},
            {"chunk_id": "bm25-only", "url": "https://www.gov.uk/bm25", "rank": 2},
        ],
    )

    assert fused[0]["chunk_id"] == "shared"
    assert fused[0]["rank"] == 1
    assert {row["chunk_id"] for row in fused} == {"dense-only", "shared", "bm25-only"}


def test_candidates_by_strategy_extracts_existing_retrieval_trace():
    trace = {
        "vector_candidates": [
            {"chunk_id": "v1", "url": "https://www.gov.uk/v1", "title": "V1", "rank": 1}
        ],
        "bm25_candidates": [
            {
                "chunk_id": "b1",
                "url": "https://www.gov.uk/b1",
                "title": "B1",
                "rank": 1,
                "bm25_score": 3.0,
            }
        ],
        "reranked_candidates": [
            {"chunk_id": "r1", "url": "https://www.gov.uk/r1", "title": "R1", "score": 1.5}
        ],
    }

    by_strategy = candidates_by_strategy(
        trace,
        strategies=["dense", "bm25", "hybrid", "hybrid_rerank"],
    )

    assert by_strategy["dense"][0]["chunk_id"] == "v1"
    assert by_strategy["bm25"][0]["score"] == 3.0
    assert {row["chunk_id"] for row in by_strategy["hybrid"]} == {"v1", "b1"}
    assert by_strategy["hybrid_rerank"][0]["chunk_id"] == "r1"


def test_candidates_from_agentic_record_uses_accepted_evidence_only():
    record = {
        "system": "agentic_rag",
        "case_id": "case_1",
        "retrieval_trace": [
            {
                "candidates": [
                    {
                        "chunk_id": "accepted",
                        "url": "https://www.gov.uk/right",
                        "title": "Right",
                        "score": 0.9,
                        "evidence_status": "accepted",
                    },
                    {
                        "chunk_id": "rejected",
                        "url": "https://www.gov.uk/wrong",
                        "title": "Wrong",
                        "score": 0.8,
                        "evidence_status": "rejected",
                    },
                ]
            }
        ],
        "citations": [{"source_id": "citation", "url": "https://www.gov.uk/citation"}],
    }

    candidates = candidates_from_agentic_record(record)

    assert [candidate["chunk_id"] for candidate in candidates] == ["accepted"]
    assert candidates[0]["stage"] == "agentic_accepted_evidence"


def test_candidates_from_agentic_record_falls_back_to_final_citations():
    record = {
        "system": "agentic_rag",
        "case_id": "case_1",
        "retrieval_trace": [],
        "citations": [
            {
                "source_id": "citation",
                "url": "https://www.gov.uk/citation",
                "title": "Citation",
                "section_title": "Eligibility",
            }
        ],
    }

    candidates = candidates_from_agentic_record(record)

    assert candidates == [
        {
            "chunk_id": "citation",
            "url": "https://www.gov.uk/citation",
            "title": "Citation",
            "section_title": "Eligibility",
            "rank": 1,
            "score": None,
            "stage": "agentic_final_citation",
        }
    ]


def test_write_retrieval_outputs_writes_summary_and_csv(tmp_path):
    records = [
        {
            "strategy": "bm25",
            "metrics": {
                "gold_source_count": 1,
                "precision_at_5": 0.2,
                "precision_at_10": 0.1,
                "hit_at_5": 1.0,
                "recall_at_5": 1.0,
                "recall_at_10": 1.0,
                "mrr_at_10": 1.0,
                "ndcg_at_10": 1.0,
            },
            "candidates": [{"chunk_id": "bm25-only"}],
        }
    ]

    write_retrieval_outputs(
        output_dir=tmp_path,
        cases_path=tmp_path / "cases.jsonl",
        records=records,
        strategies=["bm25"],
        top_k=10,
        knowledge_base_id=None,
        category_mode="none",
    )

    summary = json.loads((tmp_path / "retrieval_summary.json").read_text(encoding="utf-8"))
    config = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    table = (tmp_path / "thesis_table_retrieval.csv").read_text(encoding="utf-8")

    assert summary["systems"]["bm25"]["mean_hit_at_5"] == 1.0
    assert config["evaluation_protocol"]["layers"]["retrieval_only"]["metrics"]
    assert config["strategy_definitions"]["bm25"].startswith("Sparse lexical")
    assert config["precision_policy"].startswith("P@k should be interpreted")
    assert "strategy,count,scored_count,mean_hit_at_5,mean_recall_at_5,mean_recall_at_10,mean_mrr_at_10,mean_ndcg_at_10,mean_precision_at_5,mean_precision_at_10" in table
    assert {path.name for path in tmp_path.iterdir()} == {
        "config.json",
        "retrieval_tables.md",
        "retrieval_scores.json",
        "retrieval_summary.json",
        "thesis_table_retrieval.csv",
    }


def test_summarize_retrieval_records_groups_by_strategy():
    summary = summarize_retrieval_records(
        [
            {"case_id": "one", "strategy": "dense", "metrics": {"hit_at_5": 1.0}},
            {"case_id": "two", "strategy": "dense", "metrics": {"hit_at_5": 0.0}},
        ]
    )

    assert summary["systems"]["dense"]["mean_hit_at_5"] == 0.5


def test_summarize_strategy_differentiation_detects_identical_candidate_lists():
    summary = summarize_strategy_differentiation(
        [
            {"case_id": "one", "strategy": "bm25", "candidates": [{"chunk_id": "a"}]},
            {"case_id": "one", "strategy": "dense", "candidates": [{"chunk_id": "a"}]},
            {"case_id": "two", "strategy": "bm25", "candidates": [{"chunk_id": "b"}]},
            {"case_id": "two", "strategy": "dense", "candidates": [{"chunk_id": "c"}]},
        ]
    )

    pair = summary["pairs"]["bm25_vs_dense"]
    assert pair["case_count"] == 2
    assert pair["identical_top_k_count"] == 1
    assert pair["identical_top_k_rate"] == 0.5


def test_retrieval_tables_markdown_formats_summary_table():
    markdown = retrieval_tables_markdown(
        {
            "systems": {
                "bm25": {
                    "count": 2,
                    "scored_count": 2,
                    "mean_precision_at_5": 0.1,
                    "mean_precision_at_10": 0.05,
                    "mean_hit_at_5": 1.0,
                    "mean_recall_at_5": 0.25,
                    "mean_recall_at_10": 0.5,
                    "mean_mrr_at_10": 0.3333,
                    "mean_ndcg_at_10": 0.4444,
                }
            }
        }
    )

    assert "| bm25 | 2 | 2 | **1.0000** | **0.2500** | **0.5000** | **0.3333** | **0.4444** |" in markdown
    assert "P@5/P@10 are still exported" in markdown
    assert "Strategy differentiation diagnostics" in markdown
