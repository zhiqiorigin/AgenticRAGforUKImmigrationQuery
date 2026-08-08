import {
  Column,
  CreateDateColumn,
  Entity,
  Index,
  PrimaryColumn,
  UpdateDateColumn,
} from 'typeorm';
import type {
  AgentTerminalStatus,
  ProductEventName,
} from '../observability.contracts';

@Entity({ name: 'bff_agent_runs' })
@Index('idx_bff_agent_runs_started_status', ['startedAt', 'status'])
export class AgentRunRecord {
  @PrimaryColumn({ name: 'run_id', type: 'varchar', length: 128 })
  runId!: string;
  @Column({ name: 'request_id', type: 'varchar', length: 128, nullable: true })
  requestId!: string | null;
  @Column({ name: 'user_id', type: 'varchar', length: 120, nullable: true })
  userId!: string | null;
  @Column({ name: 'conversation_id', type: 'uuid', nullable: true })
  conversationId!: string | null;
  @Column({ type: 'varchar', length: 40 }) status!:
    | AgentTerminalStatus
    | 'started';
  @Column({ type: 'varchar', length: 80, nullable: true }) handler!:
    | string
    | null;
  @Column({ type: 'varchar', length: 80, nullable: true }) route!:
    | string
    | null;
  @Column({ name: 'duration_ms', type: 'int', nullable: true }) durationMs!:
    | number
    | null;
  @Column({ name: 'input_tokens', type: 'bigint', default: 0 })
  inputTokens!: string;
  @Column({ name: 'output_tokens', type: 'bigint', default: 0 })
  outputTokens!: string;
  @Column({ name: 'total_tokens', type: 'bigint', default: 0 })
  totalTokens!: string;
  @Column({ name: 'estimated_cost_micros', type: 'bigint', default: 0 })
  estimatedCostMicros!: string;
  @Column({ name: 'usage_verified', type: 'boolean', default: false })
  usageVerified!: boolean;
  @Column({ name: 'error_code', type: 'varchar', length: 80, nullable: true })
  errorCode!: string | null;
  @Column({ name: 'started_at', type: 'timestamptz' }) startedAt!: Date;
  @Column({ name: 'completed_at', type: 'timestamptz', nullable: true })
  completedAt!: Date | null;
  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;
  @UpdateDateColumn({ name: 'updated_at', type: 'timestamptz' })
  updatedAt!: Date;
}

@Entity({ name: 'bff_llm_usage_records' })
@Index('uq_bff_llm_usage_run_call', ['runId', 'callId'], { unique: true })
export class LlmUsageRecord {
  @PrimaryColumn('uuid') id!: string;
  @Column({ name: 'run_id', type: 'varchar', length: 128 }) runId!: string;
  @Column({ name: 'call_id', type: 'varchar', length: 128 }) callId!: string;
  @Column({ type: 'varchar', length: 40 }) provider!: string;
  @Column({ type: 'varchar', length: 120 }) model!: string;
  @Column({ type: 'varchar', length: 80 }) operation!: string;
  @Column({ name: 'input_tokens', type: 'bigint', default: 0 })
  inputTokens!: string;
  @Column({ name: 'output_tokens', type: 'bigint', default: 0 })
  outputTokens!: string;
  @Column({ name: 'total_tokens', type: 'bigint', default: 0 })
  totalTokens!: string;
  @Column({ name: 'cached_input_tokens', type: 'bigint', default: 0 })
  cachedInputTokens!: string;
  @Column({ name: 'reasoning_tokens', type: 'bigint', default: 0 })
  reasoningTokens!: string;
  @Column({ name: 'duration_ms', type: 'int', default: 0 }) durationMs!: number;
  @Column({ type: 'varchar', length: 30, default: 'completed' })
  status!: string;
  @Column({ name: 'retry_index', type: 'int', default: 0 }) retryIndex!: number;
  @Column({ name: 'estimated_cost_micros', type: 'bigint', default: 0 })
  estimatedCostMicros!: string;
  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;
}

@Entity({ name: 'bff_product_events' })
@Index('idx_bff_product_events_name_time', ['name', 'occurredAt'])
export class ProductEventRecord {
  @PrimaryColumn({ name: 'event_id', type: 'varchar', length: 64 })
  eventId!: string;
  @Column({ name: 'schema_version', type: 'varchar', length: 30 })
  schemaVersion!: string;
  @Column({ type: 'varchar', length: 80 }) name!: ProductEventName;
  @Column({ name: 'user_id', type: 'varchar', length: 120, nullable: true })
  userId!: string | null;
  @Column({ name: 'session_id', type: 'varchar', length: 80 })
  sessionId!: string;
  @Column({ name: 'request_id', type: 'varchar', length: 128, nullable: true })
  requestId!: string | null;
  @Column({ name: 'run_id', type: 'varchar', length: 128, nullable: true })
  runId!: string | null;
  @Column({ type: 'jsonb', default: () => "'{}'::jsonb" }) dimensions!: Record<
    string,
    string | number | boolean
  >;
  @Column({ name: 'occurred_at', type: 'timestamptz' }) occurredAt!: Date;
  @CreateDateColumn({ name: 'received_at', type: 'timestamptz' })
  receivedAt!: Date;
}

@Entity({ name: 'bff_durable_audit_logs' })
@Index('idx_bff_durable_audit_time_action', ['createdAt', 'action'])
export class DurableAuditLogRecord {
  @PrimaryColumn('uuid') id!: string;
  @Column({ name: 'user_id', type: 'varchar', length: 120, nullable: true })
  userId!: string | null;
  @Column({ type: 'varchar', length: 120 }) action!: string;
  @Column({
    name: 'resource_type',
    type: 'varchar',
    length: 80,
    nullable: true,
  })
  resourceType!: string | null;
  @Column({ name: 'resource_id', type: 'varchar', length: 128, nullable: true })
  resourceId!: string | null;
  @Column({ type: 'varchar', length: 20 }) result!: 'success' | 'failure';
  @Column({ type: 'jsonb', nullable: true }) metadata!: Record<
    string,
    unknown
  > | null;
  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;
}
