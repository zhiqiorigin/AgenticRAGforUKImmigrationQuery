import { Entity, PrimaryGeneratedColumn, Column, CreateDateColumn, UpdateDateColumn } from 'typeorm';

@Entity('knowledge_bases')
export class KnowledgeBaseEntity {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ length: 255 })
  name: string;

  @Column({ type: 'text', nullable: true })
  description?: string;

  @Column({ name: 'owner_id', length: 100 })
  ownerId: string;

  @Column({ name: 'vector_namespace', unique: true })
  vectorNamespace: string;

  @Column({ type: 'jsonb', name: 'embedding_config' })
  embeddingConfig: {
    provider: string;
    model: string;
    dimensions: number;
  };

  @Column({ type: 'jsonb', name: 'default_chunk_config' })
  defaultChunkConfig: {
    strategy: string;
    chunkSize: number;
    chunkOverlap: number;
  };

  @Column({ type: 'jsonb', name: 'default_retrieval_config', nullable: true })
  defaultRetrievalConfig?: {
    topK: number;
    scoreThreshold?: number;
  };

  @Column({
    type: 'enum',
    enum: ['ACTIVE', 'ARCHIVED'],
    default: 'ACTIVE',
  })
  status: 'ACTIVE' | 'ARCHIVED';

  @Column({ type: 'int', default: 1 })
  version: number;

  @Column({ type: 'jsonb', nullable: true })
  metadata?: Record<string, any>;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}