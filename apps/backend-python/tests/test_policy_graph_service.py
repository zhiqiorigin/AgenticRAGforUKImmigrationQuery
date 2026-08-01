from types import SimpleNamespace
from uuid import uuid4

from app.services.policy_graph_service import PolicyGraphService


def _document(
    *,
    title: str,
    category: str,
    category_id: int,
    parent_category_id: int,
    category_level: int,
):
    return SimpleNamespace(
        id=uuid4(),
        title=title,
        url=f"https://www.gov.uk/{title.lower().replace(' ', '-')}",
        category=category,
        metadata_json={
            "category_id": category_id,
            "parent_category_id": parent_category_id,
            "category_level": category_level,
        },
    )


def test_builds_complete_parent_child_graph_without_page_limit() -> None:
    route = _document(
        title="Skilled Worker visa",
        category="work-visas",
        category_id=20,
        parent_category_id=3,
        category_level=2,
    )
    child = _document(
        title="Skilled Worker visa documents",
        category="work-visas",
        category_id=21,
        parent_category_id=20,
        category_level=3,
    )
    extra_pages = [
        _document(
            title=f"Work guidance {index}",
            category="work-visas",
            category_id=1000 + index,
            parent_category_id=3,
            category_level=2,
        )
        for index in range(120)
    ]

    graph = PolicyGraphService().build(
        [route, child, *extra_pages],
        knowledge_base_id="kb-1",
        version_label="v1",
    )

    assert graph.corpus.total_documents == 122
    assert len([node for node in graph.nodes if node.type == "page"]) == 122
    child_node = next(node for node in graph.nodes if node.id == str(child.id))
    route_node = next(node for node in graph.nodes if node.id == str(route.id))
    assert child_node.parent_id == str(route.id)
    assert child_node.depth == 3
    assert route_node.child_count == 1


def test_falls_back_to_topic_when_parent_is_ambiguous_or_cross_topic() -> None:
    wrong_topic_parent = _document(
        title="Polluted parent",
        category="student-visas",
        category_id=20,
        parent_category_id=4,
        category_level=2,
    )
    child = _document(
        title="Skilled Worker visa documents",
        category="work-visas",
        category_id=21,
        parent_category_id=20,
        category_level=3,
    )

    graph = PolicyGraphService().build([wrong_topic_parent, child])
    child_node = next(node for node in graph.nodes if node.id == str(child.id))

    assert child_node.parent_id == "category:work-visas"
    assert child_node.depth == 2
