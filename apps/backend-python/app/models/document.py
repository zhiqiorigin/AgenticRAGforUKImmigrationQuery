"""
Document model - 简化版，只保留核心字段
"""
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, Text
import uuid

from app.database import Base
from app.models.types import GUID


class Document(Base):
    """
    文档表 - 存储上传的文档元数据
    
    不需要复杂的 KnowledgeBase 关联，直接存储文档
    向量存储在 pgvector 的单独表中
    """
    __tablename__ = "documents"
    
    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    
    # 文件信息
    filename = Column(String(255), nullable=False)  # 存储的文件名
    original_name = Column(String(255), nullable=False, index=True)  # 原始文件名
    file_path = Column(String(500), nullable=False)  # 文件路径
    file_type = Column(String(50), nullable=False)  # pdf, docx, txt, md
    file_size = Column(Integer, nullable=False)  # 字节
    
    # 向量化信息
    chunk_count = Column(Integer, default=0)  # 分块数量
    
    # 可选的元数据
    title = Column(String(500), nullable=True)  # 文档标题
    description = Column(Text, nullable=True)  # 文档描述
    tags = Column(String(500), nullable=True)  # 标签，逗号分隔
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<Document(id={self.id}, name={self.original_name})>"
