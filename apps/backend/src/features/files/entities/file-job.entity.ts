import {
  Entity,
  Column,
  PrimaryGeneratedColumn,
  CreateDateColumn,
  UpdateDateColumn,
  ManyToOne,
  JoinColumn,
} from 'typeorm';
import { FileEntity } from './file.entity';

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

@Entity('file_jobs')
export class FileJobEntity {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ name: 'file_id' })
  fileId: string;

  @ManyToOne(() => FileEntity, { onDelete: 'CASCADE' })
  @JoinColumn({ name: 'file_id' })
  file: FileEntity;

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

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}