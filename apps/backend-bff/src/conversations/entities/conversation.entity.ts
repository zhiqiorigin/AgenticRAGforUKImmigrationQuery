import { AgenticChatResponseDto } from '../../chat/dto/chat-response.dto';

export type ConversationMode = 'agentic' | 'rag';
export type ConversationStatus = 'active' | 'archived';
export type MessageRole = 'user' | 'assistant' | 'system';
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
  createdAt: string;
  updatedAt: string;
  archivedAt?: string | null;
}
