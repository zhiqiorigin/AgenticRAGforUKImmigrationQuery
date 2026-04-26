import hashlib

from sqlalchemy.orm import Session

from app.core.embedding.service import get_embedding_service
from app.core.vectorization.chunker import Chunker
from app.core.vectorization.text_cleaner import TextCleaner
from app.core.vectorization.token_counter import TokenCounter
from app.models.document_chunk import DocumentChunk
from app.models.knowledge_base import KnowledgeBase
from app.models.source_document import SourceDocument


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
        chunks = chunker.chunk(cleaned_text)
        if not chunks:
            db.commit()
            return 0

        embedding_texts = [
            self._build_embedding_text(document=document, content=content)
            for content in chunks
        ]
        embeddings = await self.embedding_service.embed_documents(embedding_texts)
        for index, (content, embedding) in enumerate(zip(chunks, embeddings)):
            chunk = DocumentChunk(
                knowledge_base_id=knowledge_base.id,
                document_id=document.id,
                chunk_index=index,
                section_title=document.title,
                content=content,
                content_hash=hashlib.sha256(content.encode("utf-8")).hexdigest(),
                embedding=embedding,
                token_count=self.token_counter.count(content),
                url=document.url,
                category=document.category,
                metadata_json={
                    "title": document.title,
                    "source": "GOV.UK",
                    "page_type": document.page_type,
                },
            )
            db.add(chunk)

        db.commit()
        return len(chunks)

    def _build_embedding_text(self, document: SourceDocument, content: str) -> str:
        metadata_parts = [
            f"Title: {document.title}",
            f"Category: {document.category or 'unknown'}",
            f"URL: {document.url}",
            "Content:",
            content,
        ]
        return "\n".join(metadata_parts)
