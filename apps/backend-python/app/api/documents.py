from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.document import (
    SourceDocumentDetailResponse,
    SourceDocumentListResponse,
)
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["Documents"])
service = DocumentService()


@router.get("", response_model=SourceDocumentListResponse)
def list_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    category: str | None = None,
    db: Session = Depends(get_db),
):
    items, total = service.list(db, skip=skip, limit=limit, category=category)
    return {"items": items, "total": total}


@router.get("/{document_id}", response_model=SourceDocumentDetailResponse)
def get_document(document_id: str, db: Session = Depends(get_db)):
    document = service.get(db, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Source document not found")
    return document
