"""
Chat API Router - 问答接口
"""
import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from app.database import get_db
from app.services.llm import get_llm_service
from app.services.rag import get_rag_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["Chat"])


class ChatRequest(BaseModel):
    """简单对话请求"""
    message: str = Field(..., min_length=1, max_length=5000)
    system_prompt: Optional[str] = None


class ChatResponse(BaseModel):
    """对话响应"""
    answer: str
    model: str


class RAGQueryRequest(BaseModel):
    """RAG 查询请求"""
    question: str = Field(..., min_length=1, max_length=5000)
    top_k: int = Field(default=5, ge=1, le=20)
    document_id: Optional[str] = None
    system_prompt: Optional[str] = None


class SourceDocument(BaseModel):
    """来源文档"""
    content: str
    score: float
    metadata: dict


class RAGQueryResponse(BaseModel):
    """RAG 查询响应"""
    question: str
    answer: str
    sources: list[SourceDocument]
    retrieval_count: int


@router.post("/simple", response_model=ChatResponse)
async def simple_chat(request: ChatRequest):
    """
    简单对话（不使用 RAG）
    
    适用于不需要文档上下文的通用对话
    """
    try:
        llm_service = get_llm_service()
        answer = await llm_service.chat(
            message=request.message,
            system_prompt=request.system_prompt
        )
        
        return {
            "answer": answer,
            "model": llm_service.model_name
        }
        
    except Exception as e:
        logger.error(f"Simple chat error: {e}")
        raise HTTPException(status_code=500, detail=f"对话失败: {str(e)}")


@router.post("/query", response_model=RAGQueryResponse)
async def rag_query(request: RAGQueryRequest, db: Session = Depends(get_db)):
    """
    RAG 问答
    
    基于上传的文档检索相关信息并回答问题
    """
    try:
        rag_service = get_rag_service()
        result = await rag_service.query(
            db=db,
            question=request.question,
            top_k=request.top_k,
            document_id=request.document_id,
            system_prompt=request.system_prompt
        )
        
        return result
        
    except Exception as e:
        logger.error(f"RAG query error: {e}")
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


@router.get("/health")
async def health_check():
    """健康检查"""
    try:
        llm_service = get_llm_service()
        return {
            "status": "healthy",
            "llm_provider": llm_service.provider,
            "llm_model": llm_service.model_name
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }
