from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.knowledge_base import KnowledgeBaseCreate, KnowledgeBaseResponse
from app.services.knowledge_base_service import KnowledgeBaseService

router = APIRouter(prefix="/knowledge-base", tags=["Knowledge Base"])
service = KnowledgeBaseService()


@router.get("", response_model=list[KnowledgeBaseResponse])
def list_knowledge_bases(db: Session = Depends(get_db)):
    return service.list(db)


@router.post("", response_model=KnowledgeBaseResponse)
def create_knowledge_base(data: KnowledgeBaseCreate, db: Session = Depends(get_db)):
    return service.create(db, data)


@router.post("/default", response_model=KnowledgeBaseResponse)
def create_default_knowledge_base(db: Session = Depends(get_db)):
    return service.get_or_create_default(db)

