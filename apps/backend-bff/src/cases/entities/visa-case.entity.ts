import {
  Column,
  CreateDateColumn,
  Entity,
  Index,
  PrimaryColumn,
  UpdateDateColumn,
} from 'typeorm';

export type VisaCaseStatus = 'active' | 'archived';

export interface ApplicationFormDataV1 {
  schemaVersion: 1;
  templateId: string;
  templateVersion: number;
  applicationRevision: number;
  applicationVersion: number;
  values: Record<string, string | null>;
}

export interface VisaCase {
  id: string;
  userId: string;
  title: string;
  status: VisaCaseStatus;
  route?: string;
  nationality?: string;
  location?: string;
  stage?: string;
  dependants?: number;
  knownFacts: Record<string, unknown>;
  missingFacts: string[];
  workflow?: Record<string, unknown>;
  workflowVersion?: number;
  applicationRevision: number;
  applicationVersion: number;
  formData?: ApplicationFormDataV1;
  createdAt: string;
  updatedAt: string;
  archivedAt?: string | null;
}

@Entity({ name: 'visa_cases' })
@Index('idx_visa_cases_user_status_updated', ['userId', 'status', 'updatedAt'])
export class VisaCaseRecord {
  @PrimaryColumn('uuid')
  id!: string;

  @Column({ name: 'user_id', type: 'varchar', length: 120 })
  userId!: string;

  @Column({ type: 'varchar', length: 120 })
  title!: string;

  @Column({ type: 'varchar', length: 20, default: 'active' })
  status!: VisaCaseStatus;

  @Column({ type: 'varchar', length: 80, nullable: true })
  route!: string | null;

  @Column({ type: 'varchar', length: 80, nullable: true })
  nationality!: string | null;

  @Column({ type: 'varchar', length: 80, nullable: true })
  location!: string | null;

  @Column({ type: 'varchar', length: 80, nullable: true })
  stage!: string | null;

  @Column({ type: 'int', nullable: true })
  dependants!: number | null;

  @Column({ name: 'known_facts', type: 'jsonb', default: () => "'{}'::jsonb" })
  knownFacts!: Record<string, unknown>;

  @Column({
    name: 'missing_facts',
    type: 'jsonb',
    default: () => "'[]'::jsonb",
  })
  missingFacts!: string[];

  @Column({ type: 'jsonb', nullable: true })
  workflow!: Record<string, unknown> | null;

  @Column({ name: 'workflow_version', type: 'int', default: 1 })
  workflowVersion!: number;

  @Column({ name: 'application_revision', type: 'int', default: 1 })
  applicationRevision!: number;

  @Column({ name: 'application_version', type: 'int', default: 1 })
  applicationVersion!: number;

  @Column({
    name: 'field_revisions',
    type: 'jsonb',
    default: () => "'{}'::jsonb",
  })
  fieldRevisions!: Record<string, number>;

  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;

  @UpdateDateColumn({ name: 'updated_at', type: 'timestamptz' })
  updatedAt!: Date;

  @Column({ name: 'archived_at', type: 'timestamptz', nullable: true })
  archivedAt!: Date | null;
}
