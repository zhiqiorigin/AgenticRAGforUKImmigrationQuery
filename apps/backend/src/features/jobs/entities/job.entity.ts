import {
  Entity,
  Column,
  PrimaryGeneratedColumn,
  CreateDateColumn,
  UpdateDateColumn,
  ManyToOne,
  JoinColumn,
  Index,
} from 'typeorm';
import { FileEntity } from '../../files/entities/file.entity';
import { KnowledgeBaseEntity } from '../../knowledgeBase/knowledgeBase.entity';

export enum JobType {
  VECTORIZE = 'vectorize',
  SUMMARY = 'summary',
  OCR = 'ocr',
}

export enum JobStatus {
  CREATED = 'created',
  QUEUED = 'queued',
  SPLITTING = 'splitting',
  EMBEDDING = 'embedding',
  STORING = 'storing',
  DONE = 'done',
  FAILED = 'failed',
}

@Entity('jobs')
@Index(['fileId', 'knowledgeBaseId', 'type'], { unique: false })
export class JobEntity {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  /**
   * === 资源归属 ===
   * Job 是对「某个文件在某个知识库中的一次处理」
   */
  @Column({ name: 'file_id' })
  @Index()
  fileId: string;

  @ManyToOne(() => FileEntity, { onDelete: 'CASCADE' })
  @JoinColumn({ name: 'file_id' })
  file: FileEntity;

  @Column({ name: 'knowledge_base_id' })
  @Index()
  knowledgeBaseId: string;

  @ManyToOne(() => KnowledgeBaseEntity, { onDelete: 'CASCADE' })
  @JoinColumn({ name: 'knowledge_base_id' })
  knowledgeBase: KnowledgeBaseEntity;

  /**
   * === 任务属性 ===
   */
  @Column({
    type: 'enum',
    enum: JobType,
  })
  type: JobType;

  @Column({
    type: 'enum',
    enum: JobStatus,
    default: JobStatus.CREATED,
  })
  status: JobStatus;

  /**
   * === 配置快照（极其重要） ===
   * Job 执行时所使用的 embedding / chunk 配置
   * 必须是“快照”，而不是引用
   */
  @Column({ name: 'config_snapshot', type: 'jsonb' })
  configSnapshot: {
    embedding: {
      provider: string;
      model: string;
      dimensions: number;
    };
    chunk: {
      strategy: string;
      chunkSize: number;
      chunkOverlap: number;
    };
    vectorNamespace?: string;
  };

  /**
   * === 任务结果 ===
   */
  @Column({ name: 'result_data', type: 'jsonb', nullable: true })
  resultData?: {
    chunkCount?: number;
    vectorCount?: number;
    durationMs?: number;
  };

  /**
   * === 错误信息 ===
   */
  @Column({ name: 'error_message', type: 'text', nullable: true })
  errorMessage?: string;

  /**
   * === 审计 & 重试支持 ===
   */
  @Column({ name: 'retry_count', default: 0 })
  retryCount: number;

  @Column({ name: 'started_at', type: 'timestamp', nullable: true })
  startedAt?: Date;

  @Column({ name: 'finished_at', type: 'timestamp', nullable: true })
  finishedAt?: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}
