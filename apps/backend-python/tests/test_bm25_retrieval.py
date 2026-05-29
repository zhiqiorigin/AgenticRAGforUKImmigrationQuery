from app.core.retrieval.bm25 import BM25Document, BM25Scorer, tokenize
from app.core.retrieval.reranker import RetrievalReranker


def test_tokenize_removes_common_stopwords():
    assert tokenize("What documents do I need for a Skilled Worker visa?") == [
        "documents",
        "skilled",
        "worker",
    ]


def test_bm25_scores_exact_policy_terms_higher():
    scorer = BM25Scorer()

    scores = scorer.score(
        query="certificate of sponsorship skilled worker",
        documents=[
            BM25Document(id="skilled", text="Skilled Worker visa certificate of sponsorship documents"),
            BM25Document(id="visitor", text="Standard Visitor visa tourism and permitted activities"),
        ],
    )

    assert scores["skilled"] > scores["visitor"]


def test_hybrid_reranker_uses_bm25_rank_as_signal():
    reranker = RetrievalReranker()

    lexical_match = reranker.score(
        query="certificate of sponsorship skilled worker",
        title="Documents you must provide",
        distance=0.25,
        vector_rank=5,
        bm25_rank=1,
        bm25_score=6.0,
        topic_name="Work in the UK",
        section_title="Documents you must provide",
        category_path=["Work in the UK", "Skilled Worker visa"],
    )
    lexical_miss = reranker.score(
        query="certificate of sponsorship skilled worker",
        title="Documents you must provide",
        distance=0.25,
        vector_rank=5,
        bm25_rank=20,
        bm25_score=0.0,
        topic_name="Work in the UK",
        section_title="Documents you must provide",
        category_path=["Work in the UK", "Skilled Worker visa"],
    )

    assert lexical_match > lexical_miss
