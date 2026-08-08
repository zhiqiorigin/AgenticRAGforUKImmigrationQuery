import {
  Column,
  CreateDateColumn,
  Entity,
  Index,
  PrimaryColumn,
} from 'typeorm';

export type ApplicationActionReceiptType =
  | 'changes_applied'
  | 'changes_rejected'
  | 'proposal_conflict'
  | 'proposal_stale'
  | 'apply_failed';

@Entity({ name: 'application_action_receipts' })
@Index('idx_application_action_receipts_conversation_created', [
  'conversationId',
  'createdAt',
])
export class ApplicationActionReceiptRecord {
  @PrimaryColumn('uuid')
  id!: string;

  @Column({ name: 'user_id', type: 'varchar', length: 120 })
  userId!: string;

  @Column({ name: 'case_id', type: 'uuid' })
  caseId!: string;

  @Column({ name: 'proposal_id', type: 'uuid' })
  proposalId!: string;

  @Column({ name: 'conversation_id', type: 'uuid', nullable: true })
  conversationId!: string | null;

  @Column({ type: 'varchar', length: 30 })
  type!: ApplicationActionReceiptType;

  @Column({ name: 'application_title', type: 'varchar', length: 120 })
  applicationTitle!: string;

  @Column({ name: 'affected_field_count', type: 'int' })
  affectedFieldCount!: number;

  @Column({ name: 'affected_field_ids', type: 'jsonb' })
  affectedFieldIds!: string[];

  @Column({ name: 'application_revision', type: 'int' })
  applicationRevision!: number;

  @Column({ name: 'application_version', type: 'int' })
  applicationVersion!: number;

  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;
}

@Entity({ name: 'application_audit_outbox' })
@Index('idx_application_audit_outbox_pending', ['publishedAt', 'createdAt'])
export class ApplicationAuditOutboxRecord {
  @PrimaryColumn('uuid')
  id!: string;

  @Column({ name: 'event_type', type: 'varchar', length: 80 })
  eventType!: string;

  @Column({ type: 'jsonb' })
  payload!: Record<string, unknown>;

  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;

  @Column({ name: 'published_at', type: 'timestamptz', nullable: true })
  publishedAt!: Date | null;
}
