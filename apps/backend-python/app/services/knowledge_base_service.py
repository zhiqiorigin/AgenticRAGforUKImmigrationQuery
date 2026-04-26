from sqlalchemy.orm import Session

from app.config import settings
from app.models.knowledge_base import KnowledgeBase
from app.schemas.knowledge_base import KnowledgeBaseCreate


class KnowledgeBaseService:
    def list(self, db: Session) -> list[KnowledgeBase]:
        return db.query(KnowledgeBase).order_by(KnowledgeBase.created_at.desc()).all()

    def get_active(self, db: Session) -> KnowledgeBase | None:
        return db.query(KnowledgeBase).filter(KnowledgeBase.is_active.is_(True)).first()

    def create(self, db: Session, data: KnowledgeBaseCreate) -> KnowledgeBase:
        kb = KnowledgeBase(
            name=data.name,
            domain=data.domain,
            source=data.source,
            source_base_url=data.source_base_url,
            version_label=data.version_label,
            embedding_provider=settings.embedding_provider,
            embedding_model=settings.embedding_model,
            embedding_dimensions=settings.embedding_dimensions,
            chunk_size=settings.default_chunk_size,
            chunk_overlap=settings.default_chunk_overlap,
            top_k=settings.default_top_k,
        )
        db.add(kb)
        db.commit()
        db.refresh(kb)
        return kb

    def get_or_create_default(self, db: Session) -> KnowledgeBase:
        existing = self.get_active(db)
        if existing:
            return existing
        return self.create(db, KnowledgeBaseCreate())

