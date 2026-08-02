import {
  Column,
  CreateDateColumn,
  Entity,
  Index,
  PrimaryColumn,
  UpdateDateColumn,
} from 'typeorm';

export type ApplicationProposalStatus =
  | 'pending_review'
  | 'partially_reviewed'
  | 'ready_to_apply'
  | 'accepted'
  | 'rejected'
  | 'conflicted'
  | 'stale'
  | 'expired';

export type ApplicationProposalSeverity =
  | 'normal'
  | 'requires_confirmation'
  | 'conflict';

export type ApplicationProposalDecision =
  | 'pending'
  | 'accept'
  | 'reject'
  | 'edited';

@Entity({ name: 'application_proposals' })
@Index('idx_application_proposals_owner_case_created', [
  'userId',
  'caseId',
  'createdAt',
])
@Index('uq_application_proposals_run_message', ['runId', 'sourceMessageId'], {
  unique: true,
})
export class ApplicationProposalRecord {
  @PrimaryColumn('uuid')
  id!: string;

  @Column({ name: 'user_id', type: 'varchar', length: 120 })
  userId!: string;

  @Column({ name: 'case_id', type: 'uuid' })
  caseId!: string;

  @Column({ name: 'conversation_id', type: 'uuid', nullable: true })
  conversationId!: string | null;

  @Column({ name: 'source_message_id', type: 'varchar', length: 128 })
  sourceMessageId!: string;

  @Column({ name: 'run_id', type: 'varchar', length: 128 })
  runId!: string;

  @Column({ type: 'varchar', length: 30 })
  status!: ApplicationProposalStatus;

  @Column({ name: 'base_application_revision', type: 'int' })
  baseApplicationRevision!: number;

  @Column({ name: 'template_id', type: 'varchar', length: 120 })
  templateId!: string;

  @Column({ name: 'template_version', type: 'int' })
  templateVersion!: number;

  @Column({ name: 'source_label', type: 'varchar', length: 120 })
  sourceLabel!: string;

  @Column({ name: 'expires_at', type: 'timestamptz' })
  expiresAt!: Date;

  @Column({ name: 'applied_at', type: 'timestamptz', nullable: true })
  appliedAt!: Date | null;

  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;

  @UpdateDateColumn({ name: 'updated_at', type: 'timestamptz' })
  updatedAt!: Date;
}

@Entity({ name: 'application_proposal_changes' })
@Index('uq_application_proposal_changes_field', ['proposalId', 'fieldId'], {
  unique: true,
})
export class ApplicationProposalChangeRecord {
  @PrimaryColumn('uuid')
  id!: string;

  @Column({ name: 'proposal_id', type: 'uuid' })
  proposalId!: string;

  @Column({ name: 'field_id', type: 'varchar', length: 120 })
  fieldId!: string;

  @Column({ name: 'field_label', type: 'varchar', length: 240 })
  fieldLabel!: string;

  @Column({ name: 'base_field_revision', type: 'int' })
  baseFieldRevision!: number;

  @Column({ name: 'current_value', type: 'text', nullable: true })
  currentValue!: string | null;

  @Column({ name: 'proposed_value', type: 'text', nullable: true })
  proposedValue!: string | null;

  @Column({ name: 'edited_value', type: 'text', nullable: true })
  editedValue!: string | null;

  @Column({ type: 'text' })
  reason!: string;

  @Column({ type: 'varchar', length: 30 })
  severity!: ApplicationProposalSeverity;

  @Column({ type: 'varchar', length: 20, default: 'pending' })
  decision!: ApplicationProposalDecision;

  @Column({ type: 'jsonb', default: () => "'[]'::jsonb" })
  citations!: Array<{ title: string; url: string }>;

  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;

  @UpdateDateColumn({ name: 'updated_at', type: 'timestamptz' })
  updatedAt!: Date;
}

@Entity({ name: 'application_proposal_apply_results' })
@Index('uq_application_proposal_apply_idempotency', [
  'userId',
  'proposalId',
  'idempotencyKey',
], { unique: true })
export class ApplicationProposalApplyResultRecord {
  @PrimaryColumn('uuid')
  id!: string;

  @Column({ name: 'user_id', type: 'varchar', length: 120 })
  userId!: string;

  @Column({ name: 'proposal_id', type: 'uuid' })
  proposalId!: string;

  @Column({ name: 'idempotency_key', type: 'varchar', length: 128 })
  idempotencyKey!: string;

  @Column({ type: 'jsonb' })
  response!: Record<string, unknown>;

  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;
}

