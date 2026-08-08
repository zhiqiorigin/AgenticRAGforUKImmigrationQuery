import { AgenticChatResponseDto } from '../../chat/dto/chat-response.dto';
import type { ChatImageAttachmentDto } from '../../chat/dto/chat-request.dto';
import {
  Column,
  CreateDateColumn,
  Entity,
  Index,
  PrimaryColumn,
  UpdateDateColumn,
} from 'typeorm';

export type ConversationMode = 'agentic' | 'rag';
export type ConversationStatus = 'active' | 'archived';
export type MessageRole = 'user' | 'assistant' | 'system';
export type ConversationMessageKind = 'chat' | 'application_action';
export type MessageStatus =
  | 'sending'
  | 'streaming'
  | 'completed'
  | 'failed'
  | 'cancelled';

export interface ConversationContext {
  category?: string;
  priorIntent?: string;
  knownFacts: Record<string, unknown>;
  missingFacts: string[];
}

export interface ConversationMessage {
  id: string;
  conversationId: string;
  role: MessageRole;
  text: string;
  status: MessageStatus;
  response?: AgenticChatResponseDto;
  kind: ConversationMessageKind;
  applicationActionReceiptId?: string;
  applicationAction?: Record<string, unknown>;
  attachments?: ChatImageAttachmentDto[];
  error?: string;
  createdAt: string;
  updatedAt: string;
}

export interface Conversation {
  id: string;
  pythonConversationId?: string | null;
  userId?: string | null;
  caseId?: string | null;
  title: string;
  mode: ConversationMode;
  status: ConversationStatus;
  context: ConversationContext;
  messageCount: number;
  sortOrder: number;
  createdAt: string;
  updatedAt: string;
  archivedAt?: string | null;
}

@Entity({ name: 'bff_conversations' })
@Index('idx_bff_conversations_user_status_updated', [
  'userId',
  'status',
  'updatedAt',
])
export class ConversationRecordEntity {
  @PrimaryColumn('uuid')
  id!: string;

  @Column({
    name: 'python_conversation_id',
    type: 'varchar',
    length: 128,
    nullable: true,
  })
  pythonConversationId!: string | null;

  @Column({ name: 'user_id', type: 'varchar', length: 120, nullable: true })
  userId!: string | null;

  @Column({ name: 'case_id', type: 'uuid', nullable: true })
  caseId!: string | null;

  @Column({ type: 'varchar', length: 120 })
  title!: string;

  @Column({ type: 'varchar', length: 20, default: 'agentic' })
  mode!: ConversationMode;

  @Column({ type: 'varchar', length: 20, default: 'active' })
  status!: ConversationStatus;

  @Column({ type: 'jsonb', default: () => "'{}'::jsonb" })
  context!: ConversationContext;

  @Column({ name: 'message_count', type: 'int', default: 0 })
  messageCount!: number;

  @Column({ name: 'sort_order', type: 'int', default: 0 })
  sortOrder!: number;

  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;

  @UpdateDateColumn({ name: 'updated_at', type: 'timestamptz' })
  updatedAt!: Date;

  @Column({ name: 'archived_at', type: 'timestamptz', nullable: true })
  archivedAt!: Date | null;
}

@Entity({ name: 'bff_conversation_messages' })
@Index('idx_bff_conversation_messages_conversation_created', [
  'conversationId',
  'createdAt',
])
export class ConversationMessageRecord {
  @PrimaryColumn('uuid')
  id!: string;

  @Column({ name: 'conversation_id', type: 'uuid' })
  conversationId!: string;

  @Column({ type: 'varchar', length: 20 })
  role!: MessageRole;

  @Column({ type: 'varchar', length: 30, default: 'chat' })
  kind!: ConversationMessageKind;

  @Column({
    name: 'application_action_receipt_id',
    type: 'uuid',
    nullable: true,
  })
  applicationActionReceiptId!: string | null;

  @Column({ name: 'application_action', type: 'jsonb', nullable: true })
  applicationAction!: Record<string, unknown> | null;

  @Column({ type: 'text' })
  text!: string;

  @Column({ type: 'jsonb', nullable: true })
  attachments!: ChatImageAttachmentDto[] | null;

  @Column({ type: 'varchar', length: 20, default: 'completed' })
  status!: MessageStatus;

  @Column({ type: 'jsonb', nullable: true })
  response!: AgenticChatResponseDto | null;

  @Column({ type: 'text', nullable: true })
  error!: string | null;

  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;

  @UpdateDateColumn({ name: 'updated_at', type: 'timestamptz' })
  updatedAt!: Date;
}
