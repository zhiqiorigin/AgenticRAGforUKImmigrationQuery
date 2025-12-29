import { Injectable, Logger, Inject, OnModuleInit } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { ChatOpenAI } from '@langchain/openai';
import { BaseChatModel } from '@langchain/core/language_models/chat_models';
import { HumanMessage, SystemMessage, AIMessage } from '@langchain/core/messages';
import type { LLMService, LLMConfig, ChatMessage, ChatOptions, ChatResponse, LLMInfo, TokenUsage } from '../interfaces/llm.interface';

@Injectable()
export class DeepSeekLLMService implements LLMService, OnModuleInit {
  private readonly logger = new Logger(DeepSeekLLMService.name);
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
      provider: 'deepseek',
      apiKey: this.configService.get<string>('DEEPSEEK_API_KEY'),
      model: this.configService.get<string>('DEEPSEEK_MODEL') || 'deepseek-chat',
      temperature: this.configService.get<number>('DEEPSEEK_TEMPERATURE') || 0.7,
      maxTokens: this.configService.get<number>('DEEPSEEK_MAX_TOKENS'),
      baseUrl: this.configService.get<string>('DEEPSEEK_BASE_URL') || 'https://api.deepseek.com/v1',
    };

    this.chatModel = new ChatOpenAI({
      openAIApiKey: this.config.apiKey,
      modelName: this.config.model,
      temperature: this.config.temperature,
      maxTokens: this.config.maxTokens,
      configuration: {
        baseURL: this.config.baseUrl,
      },
    });

    this.logger.log(`DeepSeek LLM service initialized: ${this.config.model}`);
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