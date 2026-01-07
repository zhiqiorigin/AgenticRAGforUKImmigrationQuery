import { IsString, IsOptional, IsObject } from 'class-validator';
import type { EmbeddingConfig, ChunkConfig, RetrievalConfig } from '../knowledgeBase.entity';

export class CreateKnowledgeBaseDto {
  @IsString()
  name: string;

  @IsOptional()
  @IsString()
  description?: string;

  @IsOptional()
  @IsString()
  vectorNamespace?: string;

  @IsOptional()
  @IsObject()
  embeddingConfig?: EmbeddingConfig;

  @IsOptional()
  @IsObject()
  defaultChunkConfig?: ChunkConfig;

  @IsOptional()
  @IsObject()
  defaultRetrievalConfig?: RetrievalConfig;

  @IsOptional()
  @IsObject()
  metadata?: Record<string, any>;
}
