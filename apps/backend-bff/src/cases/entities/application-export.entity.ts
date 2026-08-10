import {
  Column,
  CreateDateColumn,
  Entity,
  Index,
  PrimaryColumn,
} from 'typeorm';

export type ApplicationExportFormat = 'pdf' | 'zip';
export type ApplicationExportStatus = 'ready' | 'failed';

export interface ApplicationExportRecord {
  id: string;
  userId: string;
  caseId: string;
  workflowVersion: number;
  format: ApplicationExportFormat;
  status: ApplicationExportStatus;
  storedName: string;
  downloadName: string;
  fileCount: number;
  size: number;
  sha256: string;
  createdAt: string;
  expiresAt: string;
}

@Entity({ name: 'application_exports' })
@Index('idx_application_exports_case_created', ['caseId', 'createdAt'])
export class ApplicationExportRecordEntity {
  @PrimaryColumn('uuid')
  id!: string;
  @Column({ name: 'user_id', type: 'varchar', length: 120 })
  userId!: string;
  @Column({ name: 'case_id', type: 'uuid' })
  caseId!: string;
  @Column({ name: 'workflow_version', type: 'int' })
  workflowVersion!: number;
  @Column({ type: 'varchar', length: 10 })
  format!: ApplicationExportFormat;
  @Column({ type: 'varchar', length: 20 })
  status!: ApplicationExportStatus;
  @Column({ name: 'stored_name', type: 'varchar', length: 500 })
  storedName!: string;
  @Column({ name: 'download_name', type: 'varchar', length: 255 })
  downloadName!: string;
  @Column({ name: 'file_count', type: 'int' })
  fileCount!: number;
  @Column({ type: 'bigint' })
  size!: string;
  @Column({ type: 'char', length: 64 })
  sha256!: string;
  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;
  @Column({ name: 'expires_at', type: 'timestamptz' })
  expiresAt!: Date;
}
