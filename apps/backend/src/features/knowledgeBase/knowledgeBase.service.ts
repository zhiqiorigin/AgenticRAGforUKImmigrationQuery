import { Injectable, NotFoundException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { KnowledgeBaseEntity, EmbeddingConfig, ChunkConfig, RetrievalConfig } from './knowledgeBase.entity';

@Injectable()
export class KnowledgeBaseService {
  constructor(
    @InjectRepository(KnowledgeBaseEntity)
    private knowledgeBaseRepository: Repository<KnowledgeBaseEntity>,
  ) {}

  async create(data: {
    name: string;
    description?: string;
    ownerId: string;
    vectorNamespace: string;
    embeddingConfig: EmbeddingConfig;
    defaultChunkConfig: ChunkConfig;
    defaultRetrievalConfig?: RetrievalConfig;
    metadata?: Record<string, any>;
  }): Promise<KnowledgeBaseEntity> {
    const knowledgeBase = this.knowledgeBaseRepository.create({
      ...data,
      status: 'ACTIVE',
      version: 1,
      embeddingLocked: true,
    });
    return this.knowledgeBaseRepository.save(knowledgeBase);
  }

  async findAll(): Promise<KnowledgeBaseEntity[]> {
    return this.knowledgeBaseRepository.find();
  }

  async findOne(id: string): Promise<KnowledgeBaseEntity> {
    const knowledgeBase = await this.knowledgeBaseRepository.findOne({ where: { id } });
    if (!knowledgeBase) {
      throw new NotFoundException(`Knowledge base with ID ${id} not found`);
    }
    return knowledgeBase;
  }

  async update(id: string, data: Partial<{
    name: string;
    description: string;
    embeddingConfig: EmbeddingConfig;
    defaultChunkConfig: ChunkConfig;
    defaultRetrievalConfig: RetrievalConfig;
    status: 'ACTIVE' | 'ARCHIVED';
    metadata: Record<string, any>;
  }>): Promise<KnowledgeBaseEntity> {
    const knowledgeBase = await this.findOne(id);
    Object.assign(knowledgeBase, data);
    knowledgeBase.version += 1;
    return this.knowledgeBaseRepository.save(knowledgeBase);
  }

  async remove(id: string): Promise<void> {
    const knowledgeBase = await this.findOne(id);
    await this.knowledgeBaseRepository.remove(knowledgeBase);
  }
}