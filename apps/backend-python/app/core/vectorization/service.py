import hashlib

from sqlalchemy.orm import Session

from app.core.embedding.service import get_embedding_service
from app.core.vectorization.chunker import Chunker
from app.core.vectorization.markdown_chunker import MarkdownChunk, MarkdownChunker
from app.core.vectorization.text_cleaner import TextCleaner
from app.core.vectorization.token_counter import TokenCounter
from app.models.document_chunk import DocumentChunk
from app.models.knowledge_base import KnowledgeBase
from app.models.source_document import SourceDocument

CHUNKER_VERSION = "markdown-heading-recursive.v1"
SPARSE_ANALYZER_VERSION = "bm25-tokenizer.v1"


class VectorizationService:
    def __init__(self):
        self.embedding_service = get_embedding_service()
        self.cleaner = TextCleaner()
        self.token_counter = TokenCounter()

    async def vectorize_document(
        self,
        db: Session,
        knowledge_base: KnowledgeBase,
        document: SourceDocument,
    ) -> int:
        db.query(DocumentChunk).filter(DocumentChunk.document_id == document.id).delete()

        chunker = Chunker(
            chunk_size=knowledge_base.chunk_size,
            chunk_overlap=knowledge_base.chunk_overlap,
        )
        cleaned_text = self.cleaner.clean(document.content)
        chunks = self._chunk_document(
            document=document,
            cleaned_text=cleaned_text,
            chunk_size=knowledge_base.chunk_size,
            chunk_overlap=knowledge_base.chunk_overlap,
            fallback_chunker=chunker,
        )
        if not chunks:
            db.commit()
            return 0

        embedding_texts = [
            self._build_embedding_text(document=document, chunk=chunk)
            for chunk in chunks
        ]
        embeddings = await self.embedding_service.embed_documents(embedding_texts)
        if len(embeddings) != len(chunks):
            raise RuntimeError(
                "Embedding provider returned an incomplete index generation"
            )
        for index, (markdown_chunk, embedding) in enumerate(zip(chunks, embeddings)):
            chunk = DocumentChunk(
                knowledge_base_id=knowledge_base.id,
                document_id=document.id,
                chunk_index=index,
                section_title=markdown_chunk.section_title,
                content=markdown_chunk.content,
                content_hash=hashlib.sha256(markdown_chunk.content.encode("utf-8")).hexdigest(),
                embedding=embedding,
                token_count=self.token_counter.count(markdown_chunk.content),
                url=document.url,
                category=document.category,
                metadata_json=self._build_chunk_metadata(document=document, chunk=markdown_chunk),
            )
            db.add(chunk)

        db.commit()
        return len(chunks)

    def _chunk_document(
        self,
        document: SourceDocument,
        cleaned_text: str,
        chunk_size: int,
        chunk_overlap: int,
        fallback_chunker: Chunker,
    ) -> list[MarkdownChunk]:
        metadata = document.metadata_json or {}
        if metadata.get("text_format") == "markdown":
            return MarkdownChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap).chunk(
                text=cleaned_text,
                document_title=document.title,
            )

        return [
            MarkdownChunk(
                content=content,
                section_title=document.title,
                section_path=[],
                section_level=None,
            )
            for content in fallback_chunker.chunk(cleaned_text)
        ]

    def _build_embedding_text(self, document: SourceDocument, chunk: MarkdownChunk) -> str:
        document_metadata = document.metadata_json or {}
        metadata_parts = [
            f"Title: {document.title}",
            f"Topic: {document_metadata.get('topic_name') or document.category or 'unknown'}",
            f"Category: {document.category or 'unknown'}",
            f"Category path: {self._format_category_path(document)}",
            f"Section: {self._format_section_path(chunk)}",
            f"URL: {document.url}",
            "Content:",
            chunk.content,
        ]
        return "\n".join(metadata_parts)

    def _build_chunk_metadata(self, document: SourceDocument, chunk: MarkdownChunk) -> dict:
        document_metadata = document.metadata_json or {}
        embedding_service = getattr(self, "embedding_service", None)
        embedding_provider = getattr(embedding_service, "provider", "unknown")
        embedding_model = getattr(embedding_service, "model_name", "unknown")
        return {
            "title": document.title,
            "source": "GOV.UK",
            "page_type": document.page_type,
            "text_format": document_metadata.get("text_format"),
            "topic_id": document_metadata.get("topic_id"),
            "topic_name": document_metadata.get("topic_name"),
            "topic_slug": document_metadata.get("topic_slug"),
            "category_path": document_metadata.get("category_path", []),
            "category_path_ids": document_metadata.get("category_path_ids", []),
            "section_title": chunk.section_title,
            "section_path": chunk.section_path,
            "section_level": chunk.section_level,
            "section_split_index": chunk.split_index,
            "chunker_version": CHUNKER_VERSION,
            "sparse_analyzer_version": SPARSE_ANALYZER_VERSION,
            "embedding_provider": embedding_provider,
            "embedding_model": embedding_model,
            "index_generation": (
                f"{CHUNKER_VERSION}:{SPARSE_ANALYZER_VERSION}:"
                f"{embedding_provider}:{embedding_model}"
            ),
        }

    def _format_section_path(self, chunk: MarkdownChunk) -> str:
        if chunk.section_path:
            return " > ".join(chunk.section_path)
        return chunk.section_title

    def _format_category_path(self, document: SourceDocument) -> str:
        metadata = document.metadata_json or {}
        category_path = metadata.get("category_path") or []
        if category_path:
            return " > ".join(category_path)
        return document.category or "unknown"
