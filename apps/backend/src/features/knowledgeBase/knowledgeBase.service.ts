import { Injectable, NotFoundException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { ConfigService } from '@nestjs/config';
import { Repository } from 'typeorm';
import { v4 as uuidv4 } from 'uuid';
import { KnowledgeBaseEntity, EmbeddingConfig, ChunkConfig, RetrievalConfig } from './knowledgeBase.entity';

@Injectable()
export class KnowledgeBaseService {
  constructor(
    @InjectRepository(KnowledgeBaseEntity)
    private knowledgeBaseRepository: Repository<KnowledgeBaseEntity>,
    private configService: ConfigService,
  ) {}

  async create(data: {
    name: string;
    description?: string;
    ownerId: string;
    vectorNamespace?: string;
    embeddingConfig?: EmbeddingConfig;
    defaultChunkConfig?: ChunkConfig;
    defaultRetrievalConfig?: RetrievalConfig;
    metadata?: Record<string, any>;
  }): Promise<KnowledgeBaseEntity> {
    // 1. 处理默认 Vector Namespace
    // 如果未提供，自动生成: kb_{uuid_short}
    const vectorNamespace = data.vectorNamespace || `kb_${uuidv4().replace(/-/g, '').substring(0, 12)}`;

    // 2. 处理默认 Embedding Config
    const embeddingConfig: EmbeddingConfig = data.embeddingConfig || {
      provider: this.configService.get('EMBEDDING_PROVIDER') || 'ollama',
      model: this.configService.get('EMBEDDING_MODEL') || 'nomic-embed-text',
      dimensions: 768, // TODO: 最好从 Embedder 服务获取，或者配置中读取
    };

    // 3. 处理默认 Chunk Config
    const defaultChunkConfig: ChunkConfig = data.defaultChunkConfig || {
      strategy: 'recursive',
      chunkSize: 1000,
      chunkOverlap: 200,
    };

    const knowledgeBase = this.knowledgeBaseRepository.create({
      ...data,
      vectorNamespace,
      embeddingConfig,
      defaultChunkConfig,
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