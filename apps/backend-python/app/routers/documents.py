"""
Documents API Router - 文档管理 API
"""
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.document import Document
from app.services.vectorization import get_vectorization_service
from app.utils.file_parser import FileParser, get_file_type
from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/documents", tags=["Documents"])

# 确保上传目录存在
Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)


class DocumentResponse(BaseModel):
    """文档响应模型"""
    id: str
    filename: str
    original_name: str
    file_type: str
    file_size: int
    chunk_count: int
    title: Optional[str]
    description: Optional[str]
    tags: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """文档列表响应"""
    items: List[DocumentResponse]
    total: int


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = None,
    description: Optional[str] = None,
    tags: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    上传文档并自动向量化
    
    支持的文件类型：PDF, DOCX, TXT, MD
    """
    try:
        # 验证文件类型
        file_type = get_file_type(file.filename)
        if file_type == 'unknown':
            raise HTTPException(status_code=400, detail="不支持的文件类型")
        
        # 保存文件
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = f"{timestamp}_{file.filename}"
        file_path = os.path.join(settings.upload_dir, safe_filename)
        
        # 读取并保存
        content = await file.read()
        
        # 检查文件大小
        if len(content) > settings.max_file_size:
            raise HTTPException(status_code=400, detail="文件大小超过限制")
        
        with open(file_path, "wb") as f:
            f.write(content)
        
        # 创建数据库记录
        doc = Document(
            filename=safe_filename,
            original_name=file.filename,
            file_path=file_path,
            file_type=file_type,
            file_size=len(content),
            title=title,
            description=description,
            tags=tags
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)
        
        # 解析文件内容
        try:
            text_content = FileParser.parse_file(file_path, file_type)
        except Exception as e:
            logger.error(f"Failed to parse file: {e}")
            raise HTTPException(status_code=400, detail=f"文件解析失败: {str(e)}")
        
        # 向量化存储
        vector_service = get_vectorization_service()
        chunk_count = await vector_service.store_document(
            db=db,
            document_id=str(doc.id),
            text=text_content,
            metadata={
                "filename": file.filename,
                "file_type": file_type,
                "title": title
            }
        )
        
        # 更新分块数量
        doc.chunk_count = chunk_count
        db.commit()
        db.refresh(doc)
        
        return doc
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")


@router.get("", response_model=DocumentListResponse)
def list_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """获取文档列表"""
    total = db.query(Document).count()
    documents = db.query(Document).offset(skip).limit(limit).all()
    
    return {
        "items": documents,
        "total": total
    }


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(document_id: str, db: Session = Depends(get_db)):
    """获取单个文档详情"""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    return doc


@router.delete("/{document_id}")
def delete_document(document_id: str, db: Session = Depends(get_db)):
    """删除文档及其向量"""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    
    # 删除向量
    vector_service = get_vectorization_service()
    vector_service.delete_document_vectors(db, document_id)
    
    # 删除文件
    try:
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)
    except Exception as e:
        logger.warning(f"Failed to delete file {doc.file_path}: {e}")
    
    # 删除数据库记录
    db.delete(doc)
    db.commit()
    
    return {"message": "删除成功", "id": document_id}
