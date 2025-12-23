import { Injectable, Logger } from '@nestjs/common';
import { ChatOpenAI } from '@langchain/openai';
import { BaseChatModel } from '@langchain/core/language_models/chat_models';
import { HumanMessage, SystemMessage, AIMessage } from '@langchain/core/messages';
import type { LLMService, LLMConfig, ChatMessage, ChatOptions, ChatResponse, LLMInfo, TokenUsage } from '../interfaces/llm.interface';

@Injectable()
export class DeepSeekLLMService implements LLMService {
  private readonly logger = new Logger(DeepSeekLLMService.name);
  private chatModel: BaseChatModel;

  constructor(private config: LLMConfig) {
    this.chatModel = new ChatOpenAI({
      openAIApiKey: config.apiKey,
      modelName: config.model,
      temperature: config.temperature || 0.7,
      maxTokens: config.maxTokens,
      configuration: {
        baseURL: config.baseUrl || 'https://api.deepseek.com/v1',
      },
    });
  }

  async chat(messages: ChatMessage[], options?: ChatOptions): Promise<ChatResponse> {
    this.logger.log(`DeepSeek chat with ${messages.length} messages`);

    try {
      // 转换消息格式
      const langchainMessages = messages.map(msg => {
        switch (msg.role) {
          case 'system':
            return new SystemMessage(msg.content);
          case 'user':
            return new HumanMessage(msg.content);
          case 'assistant':
            return new AIMessage(msg.content);
          default:
            return new HumanMessage(msg.content);
        }
      });

      const response = await this.chatModel.invoke(langchainMessages);

      return {
        content: response.content as string,
        usage: response.response_metadata?.tokenUsage as TokenUsage | undefined,
        finishReason: response.response_metadata?.finishReason as string | undefined,
        metadata: {
          provider: 'deepseek',
          model: this.config.model,
        },
      };
    } catch (error) {
      this.logger.error('DeepSeek chat failed', error);
      throw error;
    }
  }

  getInfo(): LLMInfo {
    return {
      provider: 'deepseek',
      model: this.config.model,
      type: 'api',
      capabilities: ['chat', 'streaming'],
    };
  }
}