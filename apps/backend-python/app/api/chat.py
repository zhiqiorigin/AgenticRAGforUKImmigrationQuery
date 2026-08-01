import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.memory.conversation_memory import InvalidConversationIdError, ConversationNotFoundError
from app.core.agent_v2.service import get_agent_v2_service
from app.core.llm.service import get_llm_service
from app.core.rag.service import get_rag_service
from app.database import get_db
from app.schemas.chat import ChatRequest, ChatResponse, RAGQueryRequest, RAGQueryResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/simple", response_model=ChatResponse)
async def simple_chat(request: ChatRequest):
    try:
        llm_service = get_llm_service()
        answer = await llm_service.generate(
            prompt=request.message,
            system_prompt=request.system_prompt,
        )
        return ChatResponse(answer=answer, model=llm_service.model_name)
    except Exception as exc:
        logger.exception("Simple chat failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/rag", response_model=RAGQueryResponse)
async def rag_query(request: RAGQueryRequest, db: Session = Depends(get_db)):
    try:
        rag_service = get_rag_service()
        return await rag_service.query(
            db=db,
            question=request.question,
            top_k=request.top_k,
            knowledge_base_id=request.knowledge_base_id,
            category=request.category,
            known_facts=request.known_facts,
            prior_intent=request.prior_intent,
            system_prompt=request.system_prompt,
        )
    except Exception as exc:
        logger.exception("RAG query failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/agentic", response_model=RAGQueryResponse)
async def agentic_query(request: RAGQueryRequest, db: Session = Depends(get_db)):
    try:
        agent_service = get_agent_v2_service()
        response = await agent_service.query(
            db=db,
            question=request.question,
            top_k=request.top_k,
            knowledge_base_id=request.knowledge_base_id,
            conversation_id=request.conversation_id,
            user_id=request.user_id,
            category=request.category,
            known_facts=request.known_facts,
            prior_intent=request.prior_intent,
            system_prompt=request.system_prompt,
        )
        db.commit()
        return response
    except InvalidConversationIdError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail="Invalid conversation_id") from exc
    except ConversationNotFoundError as exc:
        db.rollback()
        raise HTTPException(status_code=404, detail="Conversation not found") from exc
    except Exception as exc:
        db.rollback()
        logger.exception("Agentic query failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/query", response_model=RAGQueryResponse)
async def legacy_rag_query(request: RAGQueryRequest, db: Session = Depends(get_db)):
    return await rag_query(request, db)
