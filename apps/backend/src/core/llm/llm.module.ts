import { Module } from '@nestjs/common';
import { LLMFactory } from './factory/llm.factory';
import { OpenAILLMService } from './providers/openai.llm';
import { OllamaLLMService } from './providers/ollama.llm';
import { DeepSeekLLMService } from './providers/deepseek.llm';
import { LLMServiceFacade } from './llm.service';

@Module({
  providers: [
    LLMFactory,
    OpenAILLMService,
    OllamaLLMService,
    DeepSeekLLMService,
    LLMServiceFacade,
    {
      provide: 'LLMService',
      useFactory: (factory: LLMFactory) => factory.createFromEnv(),
      inject: [LLMFactory],
    },
  ],
  exports: [
    'LLMService',
    LLMServiceFacade,
    LLMFactory,
  ],
})
export class LLMModule {}