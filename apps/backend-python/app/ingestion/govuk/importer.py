import hashlib
import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.vectorization.service import VectorizationService
from app.ingestion.govuk.normalizer import GovUkNormalizer
from app.ingestion.govuk.schemas import GovUkRecord
from app.models.document_chunk import DocumentChunk
from app.models.source_document import SourceDocument
from app.services.import_service import ImportRunService
from app.services.knowledge_base_service import KnowledgeBaseService


class GovUkImporter:
    def __init__(self):
        self.normalizer = GovUkNormalizer()
        self.kb_service = KnowledgeBaseService()
        self.import_run_service = ImportRunService()
        self.vectorization_service = VectorizationService()

    async def import_jsonl(
        self,
        db: Session,
        file_path: str,
        corpus_version: str,
        vectorize: bool = True,
        replace_existing_url: bool = False,
    ):
        path = Path(file_path)
        knowledge_base = self.kb_service.get_or_create_default(db)
        run = self.import_run_service.start(
            db=db,
            knowledge_base_id=str(knowledge_base.id),
            source_file=str(path),
            corpus_version=corpus_version,
        )

        document_count = 0
        chunk_count = 0
        skipped_count = 0

        try:
            with path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    record = GovUkRecord.model_validate(json.loads(line))
                    normalized = self.normalizer.normalize(record)
                    content_hash = hashlib.sha256(normalized.content.encode("utf-8")).hexdigest()

                    existing_same_content = (
                        db.query(SourceDocument)
                        .filter(
                            SourceDocument.knowledge_base_id == knowledge_base.id,
                            SourceDocument.url == normalized.url,
                            SourceDocument.content_hash == content_hash,
                        )
                        .first()
                    )
                    if existing_same_content:
                        skipped_count += 1
                        continue

                    existing_by_url = (
                        db.query(SourceDocument)
                        .filter(
                            SourceDocument.knowledge_base_id == knowledge_base.id,
                            SourceDocument.url == normalized.url,
                        )
                        .first()
                    )
                    if existing_by_url and not replace_existing_url:
                        skipped_count += 1
                        continue

                    if existing_by_url:
                        document = existing_by_url
                        document.title = normalized.title
                        document.category = normalized.category
                        document.subcategory = normalized.subcategory
                        document.page_type = normalized.page_type
                        document.content = normalized.content
                        document.content_hash = content_hash
                        document.last_crawled_at = normalized.last_crawled_at
                        document.last_updated_at = normalized.last_updated_at
                        document.metadata_json = normalized.metadata
                        db.query(DocumentChunk).filter(DocumentChunk.document_id == document.id).delete(
                            synchronize_session=False
                        )
                    else:
                        document = SourceDocument(
                            knowledge_base_id=knowledge_base.id,
                            title=normalized.title,
                            url=normalized.url,
                            category=normalized.category,
                            subcategory=normalized.subcategory,
                            page_type=normalized.page_type,
                            content=normalized.content,
                            content_hash=content_hash,
                            last_crawled_at=normalized.last_crawled_at,
                            last_updated_at=normalized.last_updated_at,
                            metadata_json=normalized.metadata,
                        )
                        db.add(document)

                    db.commit()
                    db.refresh(document)
                    document_count += 1

                    if vectorize:
                        chunk_count += await self.vectorization_service.vectorize_document(
                            db=db,
                            knowledge_base=knowledge_base,
                            document=document,
                    )

            return self.import_run_service.complete(
                db=db,
                run=run,
                document_count=document_count,
                chunk_count=chunk_count,
                skipped_count=skipped_count,
            )
        except Exception as exc:
            db.rollback()
            self.import_run_service.fail(db, run, str(exc))
            raise
