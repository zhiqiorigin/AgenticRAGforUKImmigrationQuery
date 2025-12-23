import { Injectable, Logger, Inject } from '@nestjs/common';
import type { LLMService, ChatMessage, ChatOptions, ChatResponse } from './interfaces/llm.interface';

/**
 * LLM 服务 Facade
 *
 * 提供更便捷的接口封装，但不包含业务逻辑
 * 主要用于简化调用和统一错误处理
 */
@Injectable()
export class LLMServiceFacade {
  private readonly logger = new Logger(LLMServiceFacade.name);

  constructor(
    @Inject('LLMService')
    private readonly llmService: LLMService,
  ) {}

  /**
   * 简单文本对话
   */
  async chatText(message: string, systemPrompt?: string, options?: ChatOptions): Promise<string> {
    const messages: ChatMessage[] = [];

    if (systemPrompt) {
      messages.push({ role: 'system', content: systemPrompt });
    }

    messages.push({ role: 'user', content: message });

    const response = await this.llmService.chat(messages, options);
    return response.content;
  }

  /**
   * 多轮对话
   */
  async chat(messages: ChatMessage[], options?: ChatOptions): Promise<ChatResponse> {
    return this.llmService.chat(messages, options);
  }

  /**
   * 获取服务信息
   */
  getInfo() {
    return this.llmService.getInfo();
  }

  /**
   * 健康检查
   */
  async healthCheck(): Promise<boolean> {
    try {
      const testMessage: ChatMessage[] = [
        { role: 'user', content: 'Hello' }
      ];

      await this.llmService.chat(testMessage, { maxTokens: 10 });
      return true;
    } catch (error) {
      this.logger.error('LLM health check failed', error);
      return false;
    }
  }
}