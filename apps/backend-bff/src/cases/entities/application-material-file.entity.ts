import {
  Column,
  CreateDateColumn,
  Entity,
  Index,
  PrimaryColumn,
  UpdateDateColumn,
} from 'typeorm';

export type MaterialScanStatus = 'clean' | 'unavailable';

export interface ApplicationMaterialFile {
  id: string;
  userId: string;
  caseId: string;
  materialId: string;
  originalName: string;
  storedName: string;
  mimeType: string;
  size: number;
  sha256: string;
  scanStatus: MaterialScanStatus;
  createdAt: string;
  updatedAt: string;
}

@Entity({ name: 'application_material_files' })
@Index('idx_application_material_files_case_material', ['caseId', 'materialId'])
export class ApplicationMaterialFileRecord {
  @PrimaryColumn('uuid')
  id!: string;
  @Column({ name: 'user_id', type: 'varchar', length: 120 })
  userId!: string;
  @Column({ name: 'case_id', type: 'uuid' })
  caseId!: string;
  @Column({ name: 'material_id', type: 'varchar', length: 120 })
  materialId!: string;
  @Column({ name: 'original_name', type: 'varchar', length: 180 })
  originalName!: string;
  @Column({ name: 'stored_name', type: 'varchar', length: 500 })
  storedName!: string;
  @Column({ name: 'mime_type', type: 'varchar', length: 100 })
  mimeType!: string;
  @Column({ type: 'bigint' })
  size!: string;
  @Column({ type: 'char', length: 64 })
  sha256!: string;
  @Column({ name: 'scan_status', type: 'varchar', length: 20 })
  scanStatus!: MaterialScanStatus;
  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;
  @UpdateDateColumn({ name: 'updated_at', type: 'timestamptz' })
  updatedAt!: Date;
}
