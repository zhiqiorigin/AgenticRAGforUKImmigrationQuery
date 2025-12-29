import {
  Entity,
  Column,
  PrimaryGeneratedColumn,
  CreateDateColumn,
  UpdateDateColumn,
} from 'typeorm';

export enum JobType {
  VECTORIZE = 'vectorize',
  SUMMARY = 'summary',
  OCR = 'ocr',
}

export enum JobStatus {
  PENDING = 'pending',
  PROCESSING = 'processing',
  DONE = 'done',
  FAILED = 'failed',
}

@Entity('jobs')
export class JobEntity {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ name: 'resource_id' })
  resourceId: string; // 关联的资源ID (文件ID等)

  @Column({ name: 'resource_type', default: 'file' })
  resourceType: string; // 资源类型 (file, document等)

  @Column({
    type: 'enum',
    enum: JobType,
  })
  type: JobType; // 任务类型

  @Column({
    type: 'enum',
    enum: JobStatus,
    default: JobStatus.PENDING,
  })
  status: JobStatus; // 任务状态

  @Column({ name: 'error_message', type: 'text', nullable: true })
  errorMessage?: string; // 失败时的错误信息

  @Column({ name: 'result_data', type: 'json', nullable: true })
  resultData?: any; // 任务结果数据 (e.g., chunkCount for vectorize)

  @Column({ name: 'config', type: 'json', nullable: true })
  config?: any; // 任务配置 (e.g., chunking options, embedding model)

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}