import { Injectable, Logger } from '@nestjs/common';
import type { LLMService, LLMConfig } from '../interfaces/llm.interface';
import { OpenAILLMService } from '../providers/openai.llm';
import { OllamaLLMService } from '../providers/ollama.llm';
import { DeepSeekLLMService } from '../providers/deepseek.llm';

@Injectable()
export class LLMFactory {
  private readonly logger = new Logger(LLMFactory.name);

  /**
   * 创建LLM服务实例
   */
  createLLMService(config: LLMConfig): LLMService {
    this.logger.log(`Creating LLM service: ${config.provider} - ${config.model}`);

    switch (config.provider) {
      case 'openai':
        return new OpenAILLMService(config);

      case 'ollama':
        return new OllamaLLMService(config);

      case 'deepseek':
        return new DeepSeekLLMService(config);

      default:
        throw new Error(`Unsupported LLM provider: ${config.provider}`);
    }
  }

  /**
   * 从环境变量创建LLM服务
   */
  createFromEnv(): LLMService {
    const provider = process.env.LLM_PROVIDER || 'ollama';
    const model = process.env.LLM_MODEL || 'deepseek-r1:8b';
    const apiKey = process.env.LLM_API_KEY;
    const baseUrl = process.env.LLM_BASE_URL;
    const temperature = parseFloat(process.env.LLM_TEMPERATURE || '0.7');
    const maxTokens = parseInt(process.env.LLM_MAX_TOKENS || '4096');

    const config: LLMConfig = {
      provider: provider as any,
      model,
      apiKey,
      baseUrl,
      temperature,
      maxTokens,
    };

    return this.createLLMService(config);
  }
}