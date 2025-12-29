import { Injectable, Logger } from '@nestjs/common';

export interface PromptTemplate {
  systemPrompt: string;
  userPrompt: string;
  contextPlaceholder?: string;
}

@Injectable()
export class RagPromptService {
  private readonly logger = new Logger(RagPromptService.name);

  /**
   * 基础RAG提示词模板
   */
  getBasicRagPrompt(question: string, context: string): PromptTemplate {
    return {
      systemPrompt: `你是一个专业的知识库助手。请基于以下提供的上下文信息回答用户问题。

请注意：
1. 如果上下文信息中包含答案，请基于上下文进行回答
2. 如果上下文信息不足以回答问题，请明确说明"根据现有知识库无法回答"
3. 保持回答准确、客观，并引用上下文中的关键信息
4. 回答要简洁明了，直接切入重点`,

      userPrompt: `上下文信息:
${context}

问题：${question}`,
    };
  }

  /**
   * 高级RAG提示词模板（支持多文档和引用）
   */
  getAdvancedRagPrompt(question: string, context: string, citations: any[]): PromptTemplate {
    const citationText = citations.length > 0
      ? `\n\n参考资料：\n${citations.map((c, i) => `[${i+1}] ${c.source || c.id}`).join('\n')}`
      : '';

    return {
      systemPrompt: `你是一个专业的知识库助手。请基于提供的上下文信息准确回答问题。

要求：
1. 基于上下文信息进行回答，不要添加外部知识
2. 如果信息不足，明确说明无法回答
3. 引用具体内容时标注来源
4. 回答要准确、客观、简洁`,

      userPrompt: `上下文信息:
${context}${citationText}

问题：${question}`,
    };
  }

  /**
   * 对话式RAG提示词（保持对话连续性）
   */
  getConversationalRagPrompt(
    question: string,
    context: string,
    conversationHistory?: Array<{role: string, content: string}>
  ): PromptTemplate {
    const historyText = conversationHistory
      ? `\n\n对话历史:\n${conversationHistory.map(h => `${h.role}: ${h.content}`).join('\n')}`
      : '';

    return {
      systemPrompt: `你是一个智能对话助手，具备知识库检索能力。请基于提供的上下文信息回答用户问题。

特点：
1. 保持对话的连贯性和友好性
2. 优先使用上下文信息回答
3. 在上下文不足时说明情况
4. 主动提供相关信息`,

      userPrompt: `${historyText}

最新上下文信息:
${context}

用户问题：${question}`,
    };
  }
}