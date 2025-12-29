import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { RAGController } from './rag.controller';
import { RagGenerationService } from './services/rag-generation.service';
import { RagRetrievalService } from './services/rag-retrieval.service';
import { RagPromptService } from './services/rag-prompt.service';
import { LLMModule } from '../llm/llm.module';
import { VectorizationModule } from '../vectorization/vectorization.module';

@Module({
  imports: [ConfigModule, LLMModule, VectorizationModule],
  controllers: [RAGController],
  providers: [RagGenerationService, RagRetrievalService, RagPromptService],
  exports: [RagGenerationService, RagRetrievalService, RagPromptService],
})
export class RAGModule {}
 