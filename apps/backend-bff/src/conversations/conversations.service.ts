import { BadRequestException, Injectable, NotFoundException } from '@nestjs/common';
import { randomUUID } from 'crypto';
import { AgenticChatRequestDto } from '../chat/dto/chat-request.dto';
import { AgenticChatResponseDto } from '../chat/dto/chat-response.dto';
import { CreateConversationDto } from './dto/create-conversation.dto';
import { ConversationListQueryDto } from './dto/conversation-list-query.dto';
import { UpdateConversationDto } from './dto/update-conversation.dto';
import {
  Conversation,
  ConversationContext,
  ConversationMessage,
  ConversationMode,
} from './entities/conversation.entity';

interface ConversationRecord extends Conversation {
  messages: ConversationMessage[];
}

@Injectable()
export class ConversationsService {
  private readonly conversations = new Map<string, ConversationRecord>();

  create(input: CreateConversationDto = {}, userId?: string): Conversation {
    const now = new Date().toISOString();
    const conversation: ConversationRecord = {
      id: randomUUID(),
      pythonConversationId: null,
      userId: userId ?? null,
      caseId: input.caseId ?? null,
      title: input.title?.trim() || 'New visa conversation',
      mode: input.mode ?? 'agentic',
      status: 'active',
      context: this.emptyContext(),
      messageCount: 0,
      messages: [],
      createdAt: now,
      updatedAt: now,
      archivedAt: null,
    };

    this.conversations.set(conversation.id, conversation);
    return this.toConversation(conversation);
  }

  list(query: ConversationListQueryDto = {}, userId?: string): {
    items: Conversation[];
    total: number;
    limit: number;
    offset: number;
  } {
    const status = query.status ?? 'active';
    const limit = query.limit ?? 20;
    const offset = query.offset ?? 0;
    const items = [...this.conversations.values()]
      .filter((conversation) => conversation.status === status)
      .filter((conversation) => !userId || conversation.userId === userId)
      .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));

    return {
      items: items.slice(offset, offset + limit).map((item) => this.toConversation(item)),
      total: items.length,
      limit,
      offset,
    };
  }

  get(id: string, userId?: string): Conversation {
    return this.toConversation(this.getRecord(id, userId));
  }

  getMessages(id: string, userId?: string): ConversationMessage[] {
    return [...this.getRecord(id, userId).messages].sort((a, b) =>
      a.createdAt.localeCompare(b.createdAt),
    );
  }

  update(id: string, input: UpdateConversationDto, userId?: string): Conversation {
    const record = this.getRecord(id, userId);
    const now = new Date().toISOString();

    if (input.title !== undefined) {
      record.title = input.title.trim() || record.title;
    }
    if (input.status !== undefined) {
      record.status = input.status;
      record.archivedAt = input.status === 'archived' ? now : null;
    }
    record.updatedAt = now;

    return this.toConversation(record);
  }

  resolvePythonConversationId(
    conversationId?: string,
    userId?: string,
  ): string | undefined {
    if (!conversationId) {
      return undefined;
    }

    const record = this.findRecord(conversationId, userId);
    if (record?.pythonConversationId) {
      return record.pythonConversationId;
    }

    return undefined;
  }

  assertCaseBinding(id: string | undefined, caseId: string | undefined, userId?: string): void {
    if (!id) return;
    const record = this.findRecord(id, userId);
    if (!record) return;
    if ((record.caseId ?? undefined) !== caseId) {
      throw new BadRequestException({
        code: 'conversation_case_mismatch',
        message: 'Conversation is not linked to the requested case',
      });
    }
  }

  saveAgenticExchange(input: {
    requestedConversationId?: string;
    mode?: ConversationMode;
    request: AgenticChatRequestDto;
    response: AgenticChatResponseDto;
    userId?: string;
  }): Conversation {
    const record = this.resolveRecordForExchange(input);
    const now = new Date().toISOString();

    record.pythonConversationId = input.response.conversationId ?? record.pythonConversationId;
    record.mode = input.mode ?? record.mode;
    record.title = this.titleFor(record, input.request.question);
    record.context = this.contextFromResponse(input.response);
    record.messages.push(
      {
        id: randomUUID(),
        conversationId: record.id,
        role: 'user',
        text: input.request.question,
        status: 'completed',
        createdAt: now,
        updatedAt: now,
      },
      {
        id: randomUUID(),
        conversationId: record.id,
        role: 'assistant',
        text: input.response.answer,
        status: 'completed',
        response: input.response,
        createdAt: now,
        updatedAt: now,
      },
    );
    record.messageCount = record.messages.length;
    record.updatedAt = now;

    return this.toConversation(record);
  }

  private resolveRecordForExchange(input: {
    requestedConversationId?: string;
    mode?: ConversationMode;
    request: AgenticChatRequestDto;
    response: AgenticChatResponseDto;
    userId?: string;
  }): ConversationRecord {
    const requestedId = input.requestedConversationId;
    if (requestedId && this.conversations.has(requestedId)) {
      return this.getRecord(requestedId, input.userId);
    }

    const pythonConversationId = input.response.conversationId ?? requestedId;
    const existingByPythonId = [...this.conversations.values()].find(
      (conversation) =>
        conversation.pythonConversationId === pythonConversationId &&
        (!input.userId || conversation.userId === input.userId),
    );
    if (existingByPythonId) {
      return existingByPythonId;
    }

    const conversation = this.create({
      title: this.questionTitle(input.request.question),
      mode: input.mode ?? 'agentic',
      caseId: input.request.caseId,
    }, input.userId) as ConversationRecord;
    const record = this.getRecord(conversation.id);
    record.pythonConversationId = input.response.conversationId ?? null;
    record.userId = input.userId ?? record.userId;
    record.caseId = input.request.caseId ?? record.caseId;
    return record;
  }

  private findRecord(id: string, userId?: string): ConversationRecord | undefined {
    const record = this.conversations.get(id);
    return record && (!userId || record.userId === userId) ? record : undefined;
  }

  private getRecord(id: string, userId?: string): ConversationRecord {
    const record = this.findRecord(id, userId);
    if (!record) {
      throw new NotFoundException({
        code: 'conversation_not_found',
        message: 'Conversation not found',
      });
    }
    return record;
  }

  private toConversation(record: ConversationRecord): Conversation {
    const { messages: _messages, ...conversation } = record;
    return { ...conversation };
  }

  private titleFor(record: ConversationRecord, question: string): string {
    return record.messageCount === 0 && record.title === 'New visa conversation'
      ? this.questionTitle(question)
      : record.title;
  }

  private questionTitle(question: string): string {
    const normalized = question.trim().replace(/\s+/g, ' ');
    return normalized.length > 80 ? `${normalized.slice(0, 77)}...` : normalized;
  }

  private contextFromResponse(response: AgenticChatResponseDto): ConversationContext {
    return {
      category: response.agentState.selectedCategories[0],
      priorIntent: response.agentState.intent ?? undefined,
      knownFacts: response.agentState.extractedFacts,
      missingFacts: response.agentState.missingFacts,
    };
  }

  private emptyContext(): ConversationContext {
    return {
      knownFacts: {},
      missingFacts: [],
    };
  }

}
