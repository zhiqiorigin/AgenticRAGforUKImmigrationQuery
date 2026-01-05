import {
  Entity,
  PrimaryGeneratedColumn,
  Column,
  CreateDateColumn,
  UpdateDateColumn,
  Index,
} from 'typeorm';

export type KnowledgeBaseStatus = 'ACTIVE' | 'ARCHIVED';

/**
 * 嵌入模型配置（创建后不可变）
 */
export interface EmbeddingConfig {
  provider: 'openai' | 'ollama' | 'deepseek';
  model: string;
  dimensions: number;
  normalize?: boolean;
}

/**
 * 文本分块配置（默认策略）
 */
export interface ChunkConfig {
  strategy: 'recursive' | 'fixed' | 'markdown';
  chunkSize: number;
  chunkOverlap: number;
}

/**
 * 默认检索配置（RAG 查询阶段使用）
 */
export interface RetrievalConfig {
  topK: number;
  scoreThreshold?: number;
}

@Entity('knowledge_bases')
export class KnowledgeBaseEntity {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ length: 255 })
  @Index()
  name: string;

  @Column({ type: 'text', nullable: true })
  description?: string;

  /**
   * 所有者（当前阶段可固定为 system）
   * 后续可扩展为 user / team / org
   */
  @Column({ name: 'owner_id', length: 100 })
  @Index()
  ownerId: string;

  /**
   * 向量命名空间（与向量库强绑定）
   */
  @Column({ name: 'vector_namespace', unique: true })
  vectorNamespace: string;

  /**
   * 嵌入模型配置（❗创建后禁止修改）
   * 决定整个 KB 的语义空间
   */
  @Column({ type: 'jsonb', name: 'embedding_config' })
  embeddingConfig: EmbeddingConfig;

  /**
   * 是否锁定 embedding 配置
   * 一旦有文件向量化后必须为 true
   */
  @Column({ name: 'embedding_locked', default: true })
  embeddingLocked: boolean;

  /**
   * 默认文本拆分策略
   * 可被 job 级别覆盖
   */
  @Column({ type: 'jsonb', name: 'default_chunk_config' })
  defaultChunkConfig: ChunkConfig;

  /**
   * 默认检索参数（查询阶段使用）
   */
  @Column({
    type: 'jsonb',
    name: 'default_retrieval_config',
    nullable: true,
  })
  defaultRetrievalConfig?: RetrievalConfig;

  @Column({
    type: 'enum',
    enum: ['ACTIVE', 'ARCHIVED'],
    default: 'ACTIVE',
  })
  status: KnowledgeBaseStatus;

  /**
   * 结构版本（非业务版本）
   * 用于配置演进、迁移
   */
  @Column({ type: 'int', default: 1 })
  version: number;

  /**
   * 扩展元数据（标签 / 来源 / 统计信息等）
   */
  @Column({ type: 'jsonb', nullable: true })
  metadata?: Record<string, any>;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}
