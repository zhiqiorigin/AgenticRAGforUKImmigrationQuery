import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { RAGController } from './rag.controller';
import { RagGenerationService } from './services/rag-generation.service';
import { RagRetrievalService } from './services/rag-retrieval.service';
import { LLMModule } from '../llm/llm.module';
import { VectorizationModule } from '../vectorization/vectorization.module';

@Module({
  imports: [ConfigModule, LLMModule, VectorizationModule],
  controllers: [RAGController],
  providers: [RagGenerationService, RagRetrievalService],
  exports: [RagGenerationService, RagRetrievalService],
})
export class RAGModule {}
 