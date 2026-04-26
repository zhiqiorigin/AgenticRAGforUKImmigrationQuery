from sqlalchemy.orm import Session

from app.models.source_document import SourceDocument


class DocumentService:
    def list(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 20,
        category: str | None = None,
    ) -> tuple[list[SourceDocument], int]:
        query = db.query(SourceDocument)
        if category:
            query = query.filter(SourceDocument.category == category)
        total = query.count()
        items = query.order_by(SourceDocument.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def get(self, db: Session, document_id: str) -> SourceDocument | None:
        return db.query(SourceDocument).filter(SourceDocument.id == document_id).first()

