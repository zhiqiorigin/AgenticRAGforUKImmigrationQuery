"""
Vectorization Service - 向量化服务
"""
import logging
from typing import List, Dict, Optional, Tuple
from langchain_ollama import OllamaEmbeddings
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy.orm import Session
from pgvector.sqlalchemy import Vector
from sqlalchemy import Column, String, Integer, text
from sqlalchemy.dialects.postgresql import UUID
import uuid

from app.config import settings
from app.database import Base, engine

logger = logging.getLogger(__name__)


class DocumentChunk(Base):
    """向量存储表"""
    __tablename__ = "document_chunks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    content = Column(String, nullable=False)
    embedding = Column(Vector(768), nullable=False)  # 默认维度，根据模型调整
    chunk_index = Column(Integer, nullable=False)
    metadata = Column(String, nullable=True)  # JSON string


class VectorizationService:
    """向量化和检索服务"""
    
    def __init__(self):
        self.provider = settings.embedding_provider
        self.model_name = settings.embedding_model
        self._embeddings = self._create_embeddings()
        self._text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
        self._ensure_vector_extension()
    
    def _ensure_vector_extension(self):
        """确保 pgvector 扩展已启用"""
        try:
            with engine.connect() as conn:
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                conn.commit()
            Base.metadata.create_all(bind=engine)
        except Exception as e:
            logger.warning(f"Failed to create vector extension: {e}")
    
    def _create_embeddings(self):
        """创建 embedding 模型"""
        if self.provider == "ollama":
            return OllamaEmbeddings(
                model=self.model_name,
                base_url=settings.embedding_base_url,
            )
        elif self.provider == "openai":
            return OpenAIEmbeddings(
                model=self.model_name,
                api_key=settings.llm_api_key,
            )
        else:
            raise ValueError(f"Unsupported embedding provider: {self.provider}")
    
    def chunk_text(self, text: str) -> List[str]:
        """文本分块"""
        return self._text_splitter.split_text(text)
    
    async def embed_text(self, text: str) -> List[float]:
        """单个文本向量化"""
        return self._embeddings.embed_query(text)
    
    async def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """批量文本向量化"""
        return self._embeddings.embed_documents(texts)
    
    async def store_document(
        self,
        db: Session,
        document_id: str,
        text: str,
        metadata: Optional[Dict] = None
    ) -> int:
        """
        存储文档向量
        返回创建的分块数量
        """
        try:
            # 删除旧的向量（如果存在）
            db.query(DocumentChunk).filter(
                DocumentChunk.document_id == document_id
            ).delete()
            
            # 文本分块
            chunks = self.chunk_text(text)
            if not chunks:
                return 0
            
            # 向量化
            embeddings = await self.embed_documents(chunks)
            
            # 存储
            for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                chunk_obj = DocumentChunk(
                    document_id=document_id,
                    content=chunk,
                    embedding=embedding,
                    chunk_index=idx,
                    metadata=str(metadata) if metadata else None
                )
                db.add(chunk_obj)
            
            db.commit()
            return len(chunks)
            
        except Exception as e:
            db.rollback()
            logger.error(f"Store document error: {e}")
            raise
    
    async def search(
        self,
        db: Session,
        query: str,
        top_k: int = 5,
        document_id: Optional[str] = None
    ) -> List[Tuple[str, float, Dict]]:
        """
        向量检索
        返回 [(content, similarity_score, metadata), ...]
        """
        try:
            # 查询向量化
            query_embedding = await self.embed_text(query)
            
            # 构建查询
            query_obj = db.query(
                DocumentChunk.content,
                DocumentChunk.embedding.cosine_distance(query_embedding).label('distance'),
                DocumentChunk.metadata,
                DocumentChunk.document_id
            )
            
            # 可选：过滤特定文档
            if document_id:
                query_obj = query_obj.filter(DocumentChunk.document_id == document_id)
            
            # 排序和限制
            results = query_obj.order_by(text('distance')).limit(top_k).all()
            
            # 转换距离为相似度分数 (1 - distance)
            return [
                (r.content, 1 - r.distance, {"document_id": str(r.document_id)})
                for r in results
            ]
            
        except Exception as e:
            logger.error(f"Search error: {e}")
            raise
    
    def delete_document_vectors(self, db: Session, document_id: str):
        """删除文档的所有向量"""
        try:
            db.query(DocumentChunk).filter(
                DocumentChunk.document_id == document_id
            ).delete()
            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"Delete vectors error: {e}")
            raise


# 全局单例
_vectorization_service: Optional[VectorizationService] = None


def get_vectorization_service() -> VectorizationService:
    """获取向量化服务实例"""
    global _vectorization_service
    if _vectorization_service is None:
        _vectorization_service = VectorizationService()
    return _vectorization_service
