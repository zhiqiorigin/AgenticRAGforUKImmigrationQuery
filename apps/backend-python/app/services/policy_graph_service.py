from collections import defaultdict
from collections.abc import Iterable

from sqlalchemy.orm import Session

from app.domain.immigration.taxonomy import TOPIC_NAMES
from app.models.source_document import SourceDocument
from app.schemas.policy_graph import (
    PolicyGraphBootstrapResponse,
    PolicyGraphCorpus,
    PolicyGraphEdge,
    PolicyGraphNode,
)
from app.services.knowledge_base_service import KnowledgeBaseService


class PolicyGraphService:
    """Build a complete, lightweight navigation graph from the active GOV.UK corpus."""

    def __init__(self) -> None:
        self.knowledge_base_service = KnowledgeBaseService()

    def bootstrap(self, db: Session) -> PolicyGraphBootstrapResponse:
        knowledge_base = self.knowledge_base_service.get_active(db)
        query = db.query(SourceDocument)
        if knowledge_base is not None:
            query = query.filter(SourceDocument.knowledge_base_id == knowledge_base.id)
        documents = query.order_by(SourceDocument.category, SourceDocument.title).all()
        return self.build(
            documents,
            knowledge_base_id=str(knowledge_base.id) if knowledge_base else None,
            version_label=knowledge_base.version_label if knowledge_base else None,
        )

    def build(
        self,
        documents: Iterable[SourceDocument],
        *,
        knowledge_base_id: str | None = None,
        version_label: str | None = None,
    ) -> PolicyGraphBootstrapResponse:
        document_list = list(documents)
        documents_by_category_id: dict[str, list[SourceDocument]] = defaultdict(list)
        for document in document_list:
            category_id = self._metadata(document).get("category_id")
            if category_id is not None:
                documents_by_category_id[str(category_id)].append(document)

        categories = sorted(
            {document.category for document in document_list if document.category},
            key=lambda slug: (list(TOPIC_NAMES).index(slug) if slug in TOPIC_NAMES else len(TOPIC_NAMES), slug),
        )
        nodes: list[PolicyGraphNode] = [
            PolicyGraphNode(
                id=self._category_node_id(category),
                label=TOPIC_NAMES.get(category, category.replace("-", " ").title()),
                type="category",
                category=category,
                child_count=0,
                depth=1,
            )
            for category in categories
        ]

        parent_by_document_id: dict[str, str] = {}
        depth_by_document_id: dict[str, int] = {}
        for document in document_list:
            document_id = str(document.id)
            parent = self._valid_parent(document, documents_by_category_id)
            if parent is None:
                parent_by_document_id[document_id] = self._category_node_id(document.category)
                depth_by_document_id[document_id] = 2
            else:
                parent_by_document_id[document_id] = str(parent.id)
                depth_by_document_id[document_id] = 3

        child_count_by_id: dict[str, int] = defaultdict(int)
        for parent_id in parent_by_document_id.values():
            child_count_by_id[parent_id] += 1

        for node in nodes:
            node.child_count = child_count_by_id[node.id]

        page_nodes = [
            PolicyGraphNode(
                id=str(document.id),
                label=document.title,
                type="page",
                parent_id=parent_by_document_id[str(document.id)],
                category=document.category,
                url=document.url,
                child_count=child_count_by_id[str(document.id)],
                depth=depth_by_document_id[str(document.id)],
            )
            for document in document_list
        ]
        page_nodes.sort(key=lambda node: (node.category or "", node.depth, node.label, node.id))
        nodes.extend(page_nodes)

        edges = [
            PolicyGraphEdge(
                id=f"{parent_id}->{document_id}",
                source=parent_id,
                target=document_id,
            )
            for document_id, parent_id in sorted(
                parent_by_document_id.items(),
                key=lambda item: (depth_by_document_id[item[0]], item[1], item[0]),
            )
        ]

        return PolicyGraphBootstrapResponse(
            corpus=PolicyGraphCorpus(
                knowledge_base_id=knowledge_base_id,
                version_label=version_label,
                total_documents=len(document_list),
            ),
            nodes=nodes,
            edges=edges,
        )

    def _valid_parent(
        self,
        document: SourceDocument,
        documents_by_category_id: dict[str, list[SourceDocument]],
    ) -> SourceDocument | None:
        metadata = self._metadata(document)
        if metadata.get("category_level") != 3:
            return None
        parent_category_id = metadata.get("parent_category_id")
        if parent_category_id is None:
            return None

        candidates = [
            candidate
            for candidate in documents_by_category_id.get(str(parent_category_id), [])
            if str(candidate.id) != str(document.id)
            and candidate.category == document.category
            and self._metadata(candidate).get("category_level") == 2
        ]
        return candidates[0] if len(candidates) == 1 else None

    def _metadata(self, document: SourceDocument) -> dict:
        metadata = document.metadata_json
        return metadata if isinstance(metadata, dict) else {}

    def _category_node_id(self, category: str | None) -> str:
        return f"category:{category or 'uncategorised'}"
