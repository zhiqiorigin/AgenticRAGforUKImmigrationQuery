"""
File parser utility - 文件解析工具
"""
import logging
from pathlib import Path
from typing import Optional
import PyPDF2
from docx import Document as DocxDocument

logger = logging.getLogger(__name__)


class FileParser:
    """文件内容解析器"""
    
    @staticmethod
    def parse_pdf(file_path: str) -> str:
        """解析 PDF 文件"""
        try:
            text_parts = []
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text = page.extract_text()
                    if text:
                        text_parts.append(text)
            return "\n\n".join(text_parts)
        except Exception as e:
            logger.error(f"Failed to parse PDF {file_path}: {e}")
            raise ValueError(f"无法解析 PDF 文件: {e}")
    
    @staticmethod
    def parse_docx(file_path: str) -> str:
        """解析 Word 文档"""
        try:
            doc = DocxDocument(file_path)
            text_parts = [para.text for para in doc.paragraphs if para.text.strip()]
            return "\n\n".join(text_parts)
        except Exception as e:
            logger.error(f"Failed to parse DOCX {file_path}: {e}")
            raise ValueError(f"无法解析 Word 文件: {e}")
    
    @staticmethod
    def parse_txt(file_path: str) -> str:
        """解析文本文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except UnicodeDecodeError:
            # 尝试其他编码
            try:
                with open(file_path, 'r', encoding='gbk') as file:
                    return file.read()
            except Exception as e:
                logger.error(f"Failed to parse TXT {file_path}: {e}")
                raise ValueError(f"无法解析文本文件: {e}")
        except Exception as e:
            logger.error(f"Failed to parse TXT {file_path}: {e}")
            raise ValueError(f"无法解析文本文件: {e}")
    
    @staticmethod
    def parse_markdown(file_path: str) -> str:
        """解析 Markdown 文件"""
        return FileParser.parse_txt(file_path)
    
    @staticmethod
    def parse_file(file_path: str, file_type: Optional[str] = None) -> str:
        """
        根据文件类型自动解析
        
        Args:
            file_path: 文件路径
            file_type: 文件类型（pdf, docx, txt, md），如果为 None 则根据扩展名判断
        
        Returns:
            解析后的文本内容
        """
        if file_type is None:
            # 从文件扩展名推断
            suffix = Path(file_path).suffix.lower()
            type_map = {
                '.pdf': 'pdf',
                '.docx': 'docx',
                '.doc': 'docx',
                '.txt': 'txt',
                '.md': 'md',
                '.markdown': 'md'
            }
            file_type = type_map.get(suffix)
            
            if file_type is None:
                raise ValueError(f"不支持的文件类型: {suffix}")
        
        # 解析
        parsers = {
            'pdf': FileParser.parse_pdf,
            'docx': FileParser.parse_docx,
            'txt': FileParser.parse_txt,
            'md': FileParser.parse_markdown,
        }
        
        parser = parsers.get(file_type)
        if parser is None:
            raise ValueError(f"不支持的文件类型: {file_type}")
        
        return parser(file_path)


def get_file_type(filename: str) -> str:
    """从文件名获取文件类型"""
    suffix = Path(filename).suffix.lower()
    type_map = {
        '.pdf': 'pdf',
        '.docx': 'docx',
        '.doc': 'docx',
        '.txt': 'txt',
        '.md': 'md',
        '.markdown': 'md'
    }
    file_type = type_map.get(suffix, 'unknown')
    return file_type
