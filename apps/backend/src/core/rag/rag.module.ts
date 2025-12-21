import { Module } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { RAGController } from './rag.controller';
import { RagGenerationService } from './services/rag-generation.service';
import { RagVectorService } from './services/rag-vector.service';
import { RagDocumentService } from './services/rag-document.service';

@Module({
  imports: [ConfigModule],
  controllers: [RAGController],
  providers: [RagGenerationService, RagVectorService, RagDocumentService],
  exports: [RagGenerationService, RagVectorService, RagDocumentService],
})
export class RAGModule {}
 