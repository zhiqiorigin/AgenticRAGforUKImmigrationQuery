"""
RAG Service - RAG 工作流编排
"""
import logging
from typing import List, Dict, Optional
from sqlalchemy.orm import Session

from app.services.llm import get_llm_service
from app.services.vectorization import get_vectorization_service

logger = logging.getLogger(__name__)


class RAGService:
    """RAG 工作流服务"""
    
    def __init__(self):
        self.llm_service = get_llm_service()
        self.vector_service = get_vectorization_service()
    
    async def query(
        self,
        db: Session,
        question: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
        system_prompt: Optional[str] = None
    ) -> Dict:
        """
        RAG 查询流程
        1. 向量检索相关文档
        2. 构建上下文
        3. LLM 生成答案
        """
        try:
            # 1. 检索相关文档片段
            search_results = await self.vector_service.search(
                db=db,
                query=question,
                top_k=top_k,
                document_id=document_id
            )
            
            if not search_results:
                return {
                    "answer": "抱歉，我找不到相关的信息来回答您的问题。",
                    "sources": [],
                    "retrieval_count": 0
                }
            
            # 2. 构建上下文
            context_parts = []
            sources = []
            
            for idx, (content, score, metadata) in enumerate(search_results, 1):
                context_parts.append(f"[文档片段 {idx}]\n{content}\n")
                sources.append({
                    "content": content,
                    "score": round(score, 4),
                    "metadata": metadata
                })
            
            context = "\n".join(context_parts)
            
            # 3. 生成答案
            answer = await self.llm_service.chat_with_context(
                question=question,
                context=context,
                system_prompt=system_prompt
            )
            
            return {
                "question": question,
                "answer": answer,
                "sources": sources,
                "retrieval_count": len(sources)
            }
            
        except Exception as e:
            logger.error(f"RAG query error: {e}")
            raise


# 全局单例
_rag_service: Optional[RAGService] = None


def get_rag_service() -> RAGService:
    """获取 RAG 服务实例"""
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
