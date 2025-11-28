import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { RAGController } from './rag.controller';
import { RAGService } from './rag.service';
import { RagGenerationService } from './services/rag-generation.service';
import { RagVectorService } from './services/rag-vector.service';

@Module({
  imports: [ConfigModule],
  controllers: [RAGController],
  providers: [RAGService, RagGenerationService, RagVectorService],
  exports: [RAGService, RagGenerationService, RagVectorService],
})
export class RAGModule {}
