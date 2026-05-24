from app.core.retrieval.reranker import RetrievalReranker


def test_title_boost_prefers_named_worker_route():
    reranker = RetrievalReranker()

    seasonal_worker_boost = reranker._title_boost(
        "What can I do on a Seasonal Worker visa?",
        "Seasonal Worker visa",
    )
    skilled_worker_boost = reranker._title_boost(
        "What can I do on a Seasonal Worker visa?",
        "Skilled Worker visa",
    )

    assert seasonal_worker_boost > skilled_worker_boost


def test_title_boost_penalizes_family_permit_for_family_visa_query():
    reranker = RetrievalReranker()

    family_visa_boost = reranker._title_boost(
        "How much does a family visa cost?",
        "Family visas: apply, extend or switch",
    )
    family_permit_boost = reranker._title_boost(
        "How much does a family visa cost?",
        "Apply for an EU Settlement Scheme family permit",
    )

    assert family_visa_boost > family_permit_boost


def test_title_boost_maps_visitor_visa_toward_standard_visitor():
    reranker = RetrievalReranker()

    standard_visitor_boost = reranker._title_boost(
        "Can I use a visitor visa for a holiday?",
        "Standard Visitor visa",
    )
    unrelated_boost = reranker._title_boost(
        "Can I use a visitor visa for a holiday?",
        "Student visa",
    )

    assert standard_visitor_boost > unrelated_boost
