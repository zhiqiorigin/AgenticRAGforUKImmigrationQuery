import { Injectable, Logger } from '@nestjs/common';
import { ChatOllama } from '@langchain/ollama';
import { BaseChatModel } from '@langchain/core/language_models/chat_models';
import { HumanMessage, SystemMessage, AIMessage } from '@langchain/core/messages';
import type { LLMService, LLMConfig, ChatMessage, ChatOptions, ChatResponse, LLMInfo, TokenUsage } from '../interfaces/llm.interface';

@Injectable()
export class OllamaLLMService implements LLMService {
  private readonly logger = new Logger(OllamaLLMService.name);
  private chatModel: BaseChatModel;

  constructor(private config: LLMConfig) {
    this.chatModel = new ChatOllama({
      model: config.model,
      temperature: config.temperature || 0.7,
      // maxTokens: config.maxTokens, // Ollama doesn't support maxTokens in constructor
      baseUrl: config.baseUrl || 'http://localhost:11434',
    });
  }

  async chat(messages: ChatMessage[], options?: ChatOptions): Promise<ChatResponse> {
    this.logger.log(`Ollama chat with ${messages.length} messages`);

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
          provider: 'ollama',
          model: this.config.model,
        },
      };
    } catch (error) {
      this.logger.error('Ollama chat failed', error);
      throw error;
    }
  }

  getInfo(): LLMInfo {
    return {
      provider: 'ollama',
      model: this.config.model,
      type: 'local',
      capabilities: ['chat', 'streaming'],
    };
  }
}