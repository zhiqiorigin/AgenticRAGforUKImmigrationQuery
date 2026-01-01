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
import { KnowledgeBaseEntity } from '../../knowledgeBase/knowledgeBase.entity';

export enum FileStatus {
  UPLOADED = 'uploaded',
  DELETED = 'deleted',
}

@Entity('files')
@Index(['knowledgeBaseId', 'originalName'], { unique: true })
export class FileEntity {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ length: 255 })
  filename: string; // 存储在磁盘上的文件名 (带时间戳)

  @Column({ name: 'original_name', length: 255 })
  originalName: string; // 用户上传时的原始文件名

  @Column({ name: 'mime_type', length: 100 })
  mimeType: string; // 文件类型 (e.g., application/pdf, text/plain)

  @Column({ type: 'integer' })
  size: number; // 文件大小 (bytes)

  @Column({ name: 'storage_path', length: 500 })
  storagePath: string; // 本地存储路径或云存储 URL

  @Column({
    type: 'enum',
    enum: FileStatus,
    default: FileStatus.UPLOADED,
  })
  status: FileStatus; // 文件状态

  @Column({ name: 'knowledge_base_id' })
  @Index()
  knowledgeBaseId: string;

  @ManyToOne(() => KnowledgeBaseEntity, { onDelete: 'CASCADE' })
  @JoinColumn({ name: 'knowledge_base_id' })
  knowledgeBase: KnowledgeBaseEntity;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}
