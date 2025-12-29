import { Injectable, Logger, Inject, OnModuleInit } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { ChatOpenAI } from '@langchain/openai';
import { BaseChatModel } from '@langchain/core/language_models/chat_models';
import { HumanMessage, SystemMessage, AIMessage } from '@langchain/core/messages';
import type { LLMService, LLMConfig, ChatMessage, ChatOptions, ChatResponse, LLMInfo, TokenUsage } from '../interfaces/llm.interface';

@Injectable()
export class OpenAILLMService implements LLMService, OnModuleInit {
  private readonly logger = new Logger(OpenAILLMService.name);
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
      provider: 'openai',
      apiKey: this.configService.get<string>('OPENAI_API_KEY'),
      model: this.configService.get<string>('OPENAI_MODEL') || 'gpt-3.5-turbo',
      temperature: this.configService.get<number>('OPENAI_TEMPERATURE') || 0.7,
      maxTokens: this.configService.get<number>('OPENAI_MAX_TOKENS'),
      baseUrl: this.configService.get<string>('OPENAI_BASE_URL'),
    };

    this.chatModel = new ChatOpenAI({
      openAIApiKey: this.config.apiKey,
      modelName: this.config.model,
      temperature: this.config.temperature,
      maxTokens: this.config.maxTokens,
      configuration: this.config.baseUrl ? { baseURL: this.config.baseUrl } : undefined,
    });

    this.logger.log(`OpenAI LLM service initialized: ${this.config.model}`);
  }

  async chat(messages: ChatMessage[], options?: ChatOptions): Promise<ChatResponse> {
    this.logger.log(`OpenAI chat with ${messages.length} messages`);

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
          provider: 'openai',
          model: this.config.model,
        },
      };
    } catch (error) {
      this.logger.error('OpenAI chat failed', error);
      throw error;
    }
  }

  getInfo(): LLMInfo {
    return {
      provider: 'openai',
      model: this.config.model,
      type: 'api',
      capabilities: ['chat', 'streaming', 'function-calling'],
    };
  }
}