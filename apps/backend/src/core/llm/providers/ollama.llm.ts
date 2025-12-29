import { Injectable, Logger, Inject, OnModuleInit } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { ChatOllama } from '@langchain/ollama';
import { BaseChatModel } from '@langchain/core/language_models/chat_models';
import { HumanMessage, SystemMessage, AIMessage } from '@langchain/core/messages';
import type { LLMService, LLMConfig, ChatMessage, ChatOptions, ChatResponse, LLMInfo, TokenUsage } from '../interfaces/llm.interface';

@Injectable()
export class OllamaLLMService implements LLMService, OnModuleInit {
  private readonly logger = new Logger(OllamaLLMService.name);
  private chatModel: BaseChatModel;
  private config: LLMConfig;

  @Inject(ConfigService)
  private configService: ConfigService;

  constructor() {
    // ConfigService will be injected automatically by NestJS
    // We need to defer initialization to onModuleInit
  }

  async onModuleInit() {
    this.config = {
      provider: 'ollama',
      model: this.configService.get<string>('OLLAMA_MODEL') || 'deepseek-r1:8b',
      temperature: this.configService.get<number>('OLLAMA_TEMPERATURE') || 0.7,
      baseUrl: this.configService.get<string>('OLLAMA_BASE_URL') || 'http://localhost:11434',
    };

    this.chatModel = new ChatOllama({
      model: this.config.model,
      temperature: this.config.temperature,
      baseUrl: this.config.baseUrl,
    });

    this.logger.log(`Ollama LLM service initialized: ${this.config.model}`);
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