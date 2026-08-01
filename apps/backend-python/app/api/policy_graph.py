from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.policy_graph import PolicyGraphBootstrapResponse
from app.services.policy_graph_service import PolicyGraphService

router = APIRouter(prefix="/policy-graph", tags=["Policy graph"])
service = PolicyGraphService()


@router.get("/bootstrap", response_model=PolicyGraphBootstrapResponse)
def get_policy_graph_bootstrap(db: Session = Depends(get_db)):
    return service.bootstrap(db)
