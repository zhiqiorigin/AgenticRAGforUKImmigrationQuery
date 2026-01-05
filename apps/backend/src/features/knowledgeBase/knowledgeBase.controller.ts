import { Controller, Get, Post, Body, Param, Patch, Delete } from '@nestjs/common';
import { KnowledgeBaseService } from './knowledgeBase.service';
import { KnowledgeBaseEntity, EmbeddingConfig, ChunkConfig, RetrievalConfig } from './knowledgeBase.entity';

@Controller('knowledgebases')
export class KnowledgeBaseController {
  constructor(private readonly knowledgeBaseService: KnowledgeBaseService) {}

  @Post()
  async create(@Body() body: {
    name: string;
    description?: string;
    vectorNamespace?: string;
    embeddingConfig?: EmbeddingConfig;
    defaultChunkConfig?: ChunkConfig;
    defaultRetrievalConfig?: RetrievalConfig;
    metadata?: Record<string, any>;
  }): Promise<KnowledgeBaseEntity> {
    return this.knowledgeBaseService.create({ ...body, ownerId: 'system_admin' });
  }

  @Get()
  async findAll(): Promise<KnowledgeBaseEntity[]> {
    return this.knowledgeBaseService.findAll();
  }

  @Get(':id')
  async findOne(@Param('id') id: string): Promise<KnowledgeBaseEntity> {
    return this.knowledgeBaseService.findOne(id);
  }

  @Patch(':id')
  async update(
    @Param('id') id: string,
    @Body() body: Partial<{
      name: string;
      description: string;
      embeddingConfig: EmbeddingConfig;
      defaultChunkConfig: ChunkConfig;
      defaultRetrievalConfig: RetrievalConfig;
      status: 'ACTIVE' | 'ARCHIVED';
      metadata: Record<string, any>;
    }>,
  ): Promise<KnowledgeBaseEntity> {
    return this.knowledgeBaseService.update(id, body);
  }

  @Delete(':id')
  async remove(@Param('id') id: string): Promise<void> {
    return this.knowledgeBaseService.remove(id);
  }
}