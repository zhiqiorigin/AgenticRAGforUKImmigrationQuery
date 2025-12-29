import { Injectable, Logger, Inject } from '@nestjs/common';
import type { LLMService } from '../interfaces/llm.interface';
import { OpenAILLMService } from '../providers/openai.llm';
import { OllamaLLMService } from '../providers/ollama.llm';
import { DeepSeekLLMService } from '../providers/deepseek.llm';

@Injectable()
export class LLMFactory {
  private readonly logger = new Logger(LLMFactory.name);

  constructor(
    @Inject(OpenAILLMService)
    private openAILLMService: OpenAILLMService,
    @Inject(OllamaLLMService)
    private ollamaLLMService: OllamaLLMService,
    @Inject(DeepSeekLLMService)
    private deepSeekLLMService: DeepSeekLLMService,
  ) {}

  /**
   * 创建LLM服务实例
   */
  createLLMService(provider: string): LLMService {
    this.logger.log(`Creating LLM service for provider: ${provider}`);

    switch (provider) {
      case 'openai':
        return this.openAILLMService;

      case 'ollama':
        return this.ollamaLLMService;

      case 'deepseek':
        return this.deepSeekLLMService;

      default:
        throw new Error(`Unsupported LLM provider: ${provider}`);
    }
  }

  /**
   * 从环境变量创建LLM服务
   */
  createFromEnv(): LLMService {
    const provider = process.env.LLM_PROVIDER || 'ollama';
    return this.createLLMService(provider);
  }
}