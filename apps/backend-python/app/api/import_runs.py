from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.import_run import ImportRunResponse
from app.services.import_service import ImportRunService

router = APIRouter(prefix="/import-runs", tags=["Import Runs"])
service = ImportRunService()


class ImportRunListResponse(BaseModel):
    items: list[ImportRunResponse]
    total: int


@router.get("", response_model=ImportRunListResponse)
def list_import_runs(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    items, total = service.list(db, skip=skip, limit=limit)
    return {"items": items, "total": total}

