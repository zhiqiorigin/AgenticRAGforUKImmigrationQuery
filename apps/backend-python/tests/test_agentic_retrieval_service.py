import pytest

from app.core.agent_v2.contracts import EvidencePack, ToolCallTrace
from app.core.agent_v2.graph.nodes.query_understanding import QueryUnderstandingNode
from app.core.agent_v2.retrieval_service import AgenticRetrievalService
from app.core.retrieval.service import RetrievalResult
from app.schemas.citation import Citation


@pytest.fixture
def anyio_backend():
    return "asyncio"


class FakeSearchTools:
    async def route_search(self, **kwargs):
        return (
            [_result("initial", "https://www.gov.uk/global-talent")],
            [_citation("initial", "https://www.gov.uk/global-talent")],
            ToolCallTrace(
                tool="route_search",
                query=kwargs["query"],
                namespace=kwargs["namespace"],
                result_count=1,
            ),
        )

    async def section_lookup(self, **kwargs):
        return (
            [_result("retry", "https://www.gov.uk/global-talent/eligibility")],
            [_citation("retry", "https://www.gov.uk/global-talent/eligibility")],
            ToolCallTrace(
                tool="section_lookup",
                query=kwargs["query"],
                namespace=kwargs["namespace"],
                result_count=1,
            ),
        )

    def result_deduplicate(self, results):
        return list({result.chunk_id: result for result in results}.values())

    def fuse_results(self, results):
        return self.result_deduplicate(results)

    def citation_deduplicate(self, citations):
        return list({citation.source_id: citation for citation in citations}.values())

    def citations_for_results(self, *, results, citations):
        by_id = {citation.source_id: citation for citation in citations}
        return [by_id[result.chunk_id] for result in results if result.chunk_id in by_id]


class FakeRuleTools:
    def fee_rule_lookup(self, **kwargs):
        return None, ToolCallTrace(tool="fee_rule_lookup", result_count=0)


class RetryOnceReviewPolicy:
    def review(self, *, question, bundle):
        if bundle.active_pass_id == "initial":
            return EvidencePack(
                evidence_sufficiency="insufficient",
                topic_match=True,
                uncovered_answer_points=[bundle.query_plan.answer_points[0].id],
                active_pass_id=bundle.active_pass_id,
            )
        return EvidencePack(
            accepted_citations=bundle.citations,
            coverage_by_answer_point={bundle.query_plan.answer_points[0].id: [bundle.citations[0].source_id]},
            evidence_sufficiency="sufficient",
            active_pass_id=bundle.active_pass_id,
        )


class AcceptReviewPolicy:
    def review(self, *, question, bundle):
        return EvidencePack(
            accepted_citations=bundle.citations,
            coverage_by_answer_point={bundle.query_plan.answer_points[0].id: [bundle.citations[0].source_id]},
            evidence_sufficiency="sufficient",
            active_pass_id=bundle.active_pass_id,
        )


async def test_agentic_retrieval_service_can_be_called_directly(anyio_backend):
    search_tools = FakeSearchTools()
    rule_tools = FakeRuleTools()
    planner = QueryUnderstandingNode(search_tools=search_tools, rule_tools=rule_tools)
    service = AgenticRetrievalService(
        query_planner=planner,
        search_tools=search_tools,
        rule_tools=rule_tools,
        evidence_review=AcceptReviewPolicy(),
    )

    result = await service.retrieve(
        db=object(),
        question="Can I apply for Global Talent without a sponsor?",
        top_k=5,
        enable_retry=False,
    )

    assert result.query_plan.category == "work-visas"
    assert result.bundle.retrieval_plan.primary_namespace == "work-visas"
    assert result.evidence_pack.evidence_sufficiency == "sufficient"
    assert [citation.source_id for citation in result.evidence_pack.accepted_citations] == ["initial"]
    assert result.retry_count == 0


async def test_agentic_retrieval_service_retries_when_evidence_is_insufficient(anyio_backend):
    search_tools = FakeSearchTools()
    rule_tools = FakeRuleTools()
    planner = QueryUnderstandingNode(search_tools=search_tools, rule_tools=rule_tools)
    service = AgenticRetrievalService(
        query_planner=planner,
        search_tools=search_tools,
        rule_tools=rule_tools,
        evidence_review=RetryOnceReviewPolicy(),
    )

    result = await service.retrieve(
        db=object(),
        question="Can I apply for Global Talent without a sponsor?",
        top_k=5,
        enable_retry=True,
    )

    assert result.retry_count == 1
    assert [item.pass_id for item in result.retrieval_passes] == ["initial", "retry-1"]
    assert result.retrieval_plan.fallback_used is True
    assert result.evidence_pack.active_pass_id == "retry-1"
    assert [citation.source_id for citation in result.evidence_pack.accepted_citations] == ["retry"]


def _result(chunk_id: str, url: str) -> RetrievalResult:
    return RetrievalResult(
        chunk_id=chunk_id,
        document_id=f"doc-{chunk_id}",
        title="Global Talent visa",
        url=url,
        category="work-visas",
        topic_name="Work visas",
        topic_slug="work-visas",
        category_path=["Visas and immigration", "Work in the UK"],
        section_path=["Eligibility"],
        section_title="Eligibility",
        content="You do not need a job offer for Global Talent.",
        score=1.0,
    )


def _citation(source_id: str, url: str) -> Citation:
    return Citation(
        source_id=source_id,
        title="Global Talent visa",
        url=url,
        category="work-visas",
        topic_name="Work visas",
        topic_slug="work-visas",
        category_path=["Visas and immigration", "Work in the UK"],
        section_path=["Eligibility"],
        section_title="Eligibility",
        snippet="You do not need a job offer for Global Talent.",
        score=1.0,
    )
