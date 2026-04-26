"""
LLM Service - 简化的大语言模型服务
"""
import logging
from typing import List, Dict, Optional
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

from app.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """LLM 服务，支持多个提供商"""
    
    def __init__(self):
        self.provider = settings.llm_provider
        self.model_name = settings.llm_model
        self._llm = self._create_llm()
    
    def _create_llm(self):
        """根据配置创建 LLM 实例"""
        if self.provider == "ollama":
            return ChatOllama(
                model=self.model_name,
                base_url=settings.llm_base_url,
                temperature=0.7,
            )
        elif self.provider == "openai":
            return ChatOpenAI(
                model=self.model_name,
                api_key=settings.llm_api_key,
                temperature=0.7,
            )
        elif self.provider == "deepseek":
            return ChatOpenAI(
                model=self.model_name,
                api_key=settings.llm_api_key,
                base_url="https://api.deepseek.com",
                temperature=0.7,
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")
    
    async def chat(
        self,
        message: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7
    ) -> str:
        """简单的对话接口"""
        try:
            messages = []
            
            if system_prompt:
                messages.append(SystemMessage(content=system_prompt))
            
            messages.append(HumanMessage(content=message))
            
            # 同步调用（LangChain 的 invoke）
            response = self._llm.invoke(messages)
            return response.content
            
        except Exception as e:
            logger.error(f"LLM chat error: {e}")
            raise
    
    async def chat_with_context(
        self,
        question: str,
        context: str,
        system_prompt: Optional[str] = None
    ) -> str:
        """基于上下文的对话（RAG）"""
        default_system = """你是一个专业的助手。请根据提供的上下文信息回答用户的问题。

规则：
1. 如果上下文中有相关信息，请基于上下文回答
2. 如果上下文中没有相关信息，请诚实地说"根据提供的信息，我无法回答这个问题"
3. 回答要准确、简洁、专业
4. 可以适当引用上下文中的原文"""
        
        prompt = f"""{system_prompt or default_system}

上下文信息：
{context}

用户问题：{question}

请回答："""
        
        return await self.chat(prompt, temperature=0.3)


# 全局单例
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """获取 LLM 服务实例"""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
