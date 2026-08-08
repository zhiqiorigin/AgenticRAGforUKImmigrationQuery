import {
  BadRequestException,
  Inject,
  Injectable,
  NotFoundException,
  Optional,
} from '@nestjs/common';
import { randomUUID } from 'crypto';
import { AgenticChatRequestDto } from '../chat/dto/chat-request.dto';
import { AgenticChatResponseDto } from '../chat/dto/chat-response.dto';
import {
  ConversationsRepository,
  InMemoryConversationsPersistence,
} from './conversations.repository';
import type { ConversationsPersistence } from './conversations.repository';
import { CreateConversationDto } from './dto/create-conversation.dto';
import { ConversationListQueryDto } from './dto/conversation-list-query.dto';
import { UpdateConversationDto } from './dto/update-conversation.dto';
import { ReorderConversationsDto } from './dto/reorder-conversations.dto';
import {
  Conversation,
  ConversationContext,
  ConversationMessage,
  ConversationMessageRecord,
  ConversationMode,
  ConversationRecordEntity,
} from './entities/conversation.entity';

@Injectable()
export class ConversationsService {
  private readonly repository: ConversationsPersistence;

  constructor(
    @Optional()
    @Inject(ConversationsRepository)
    repository?: ConversationsPersistence,
  ) {
    this.repository = repository ?? new InMemoryConversationsPersistence();
  }

  async create(
    input: CreateConversationDto = {},
    userId?: string,
  ): Promise<Conversation> {
    const record = this.repository.createConversation({
      id: randomUUID(),
      pythonConversationId: null,
      userId: userId ?? null,
      caseId: input.caseId ?? null,
      title: input.title?.trim() || 'New visa conversation',
      mode: input.mode ?? 'agentic',
      status: 'active',
      context: this.emptyContext(),
      messageCount: 0,
      sortOrder: 0,
      archivedAt: null,
    });
    return this.toConversation(await this.repository.saveConversation(record));
  }

  async list(
    query: ConversationListQueryDto = {},
    userId?: string,
  ): Promise<{
    items: Conversation[];
    total: number;
    limit: number;
    offset: number;
  }> {
    const status = query.status ?? 'active';
    const limit = query.limit ?? 20;
    const offset = query.offset ?? 0;
    const [records, total] = await this.repository.list(
      status,
      limit,
      offset,
      userId,
    );
    return {
      items: records.map((record) => this.toConversation(record)),
      total,
      limit,
      offset,
    };
  }

  async get(id: string, userId?: string): Promise<Conversation> {
    return this.toConversation(await this.getRecord(id, userId));
  }

  async getMessages(
    id: string,
    userId?: string,
  ): Promise<ConversationMessage[]> {
    await this.getRecord(id, userId);
    return (await this.repository.getMessages(id)).map((message) =>
      this.toMessage(message),
    );
  }

  async update(
    id: string,
    input: UpdateConversationDto,
    userId?: string,
  ): Promise<Conversation> {
    const record = await this.getRecord(id, userId);
    if (input.title !== undefined) {
      record.title = input.title.trim() || record.title;
    }
    if (input.status !== undefined) {
      record.status = input.status;
      record.archivedAt = input.status === 'archived' ? new Date() : null;
    }
    return this.toConversation(await this.repository.saveConversation(record));
  }

  async reorder(
    input: ReorderConversationsDto,
    userId?: string,
  ): Promise<{ orderedIds: string[] }> {
    if (!(await this.repository.reorderOwned(input.orderedIds, userId))) {
      throw new NotFoundException({
        code: 'conversation_not_found',
        message: 'One or more conversations could not be reordered',
      });
    }
    return { orderedIds: input.orderedIds };
  }

  async delete(
    id: string,
    userId?: string,
  ): Promise<{ deleted: true; id: string }> {
    await this.getRecord(id, userId);
    if (!(await this.repository.deleteOwned(id, userId))) {
      throw new NotFoundException({
        code: 'conversation_not_found',
        message: 'Conversation not found',
      });
    }
    return { deleted: true, id };
  }

  async resolvePythonConversationId(
    conversationId?: string,
    userId?: string,
  ): Promise<string | undefined> {
    if (!conversationId) return undefined;
    const record = await this.repository.findOwned(conversationId, userId);
    return record?.pythonConversationId ?? undefined;
  }

  async assertCaseBinding(
    id: string | undefined,
    caseId: string | undefined,
    userId?: string,
  ): Promise<void> {
    if (!id) return;
    const record = await this.repository.findOwned(id, userId);
    if (!record) return;
    if (record.caseId && caseId && record.caseId !== caseId) {
      throw new BadRequestException({
        code: 'conversation_case_mismatch',
        message: 'Conversation is not linked to the requested case',
      });
    }
  }

  async getCaseBinding(
    id: string | undefined,
    userId?: string,
  ): Promise<string | undefined> {
    if (!id) return undefined;
    return (await this.repository.findOwned(id, userId))?.caseId ?? undefined;
  }

  async bindCaseOnce(
    id: string | undefined,
    caseId: string,
    userId?: string,
  ): Promise<void> {
    if (!id) return;
    const record = await this.repository.findOwned(id, userId);
    if (!record) return;
    if (record.caseId && record.caseId !== caseId) {
      throw new BadRequestException({
        code: 'conversation_case_mismatch',
        message: 'Use a new conversation to work on another application.',
      });
    }
    if (!record.caseId) {
      record.caseId = caseId;
      await this.repository.saveConversation(record);
    }
  }

  async saveAgenticExchange(input: {
    requestedConversationId?: string;
    mode?: ConversationMode;
    request: AgenticChatRequestDto;
    response: AgenticChatResponseDto;
    userId?: string;
  }): Promise<Conversation> {
    const record = await this.resolveRecordForExchange(input);
    const now = new Date();

    record.pythonConversationId =
      input.response.conversationId ?? record.pythonConversationId;
    record.mode = input.mode ?? record.mode;
    record.title = this.titleFor(record, input.request.question);
    record.context = this.contextFromResponse(input.response);
    record.messageCount += 2;

    // Only the completed user turn and canonical final answer are persisted.
    // ReAct thinking, tool events, retrieval traces and answer deltas remain ephemeral.
    const messages = [
      Object.assign(new ConversationMessageRecord(), {
        id: randomUUID(),
        conversationId: record.id,
        role: 'user' as const,
        kind: 'chat' as const,
        applicationActionReceiptId: null,
        applicationAction: null,
        text: input.request.question,
        attachments: input.request.attachments ?? null,
        status: 'completed' as const,
        response: null,
        error: null,
        createdAt: now,
        updatedAt: now,
      }),
      Object.assign(new ConversationMessageRecord(), {
        id: randomUUID(),
        conversationId: record.id,
        role: 'assistant' as const,
        kind: 'chat' as const,
        applicationActionReceiptId: null,
        applicationAction: null,
        text: input.response.answer,
        attachments: null,
        status: 'completed' as const,
        response: input.response,
        error: null,
        createdAt: now,
        updatedAt: now,
      }),
    ];
    const saved = await this.repository.saveExchange(record, messages);
    return this.toConversation(saved);
  }

  async saveCancelledExchange(input: {
    requestedConversationId?: string;
    mode?: ConversationMode;
    request: AgenticChatRequestDto;
    userId?: string;
    partialText?: string;
  }): Promise<Conversation> {
    const record = await this.resolveRecordForCancelledExchange(input);
    const now = new Date();

    record.mode = input.mode ?? record.mode;
    record.title = this.titleFor(record, input.request.question);
    record.messageCount += 2;

    const messages = [
      Object.assign(new ConversationMessageRecord(), {
        id: randomUUID(),
        conversationId: record.id,
        role: 'user' as const,
        kind: 'chat' as const,
        applicationActionReceiptId: null,
        applicationAction: null,
        text: input.request.question,
        attachments: input.request.attachments ?? null,
        status: 'completed' as const,
        response: null,
        error: null,
        createdAt: now,
        updatedAt: now,
      }),
      Object.assign(new ConversationMessageRecord(), {
        id: randomUUID(),
        conversationId: record.id,
        role: 'assistant' as const,
        kind: 'chat' as const,
        applicationActionReceiptId: null,
        applicationAction: null,
        text: input.partialText ?? '',
        attachments: null,
        status: 'cancelled' as const,
        response: null,
        error: 'Generation stopped',
        createdAt: now,
        updatedAt: now,
      }),
    ];
    const saved = await this.repository.saveExchange(record, messages);
    return this.toConversation(saved);
  }

  private async resolveRecordForCancelledExchange(input: {
    requestedConversationId?: string;
    mode?: ConversationMode;
    request: AgenticChatRequestDto;
    userId?: string;
  }): Promise<ConversationRecordEntity> {
    if (input.requestedConversationId) {
      const existing = await this.repository.findOwned(
        input.requestedConversationId,
        input.userId,
      );
      if (existing) return existing;
      const existsForAnotherUser = await this.repository.findOwned(
        input.requestedConversationId,
      );
      if (existsForAnotherUser) {
        throw new NotFoundException({
          code: 'conversation_not_found',
          message: 'Conversation not found',
        });
      }
    }

    return this.repository.createConversation({
      id: randomUUID(),
      pythonConversationId: null,
      userId: input.userId ?? null,
      caseId: input.request.caseId ?? null,
      title: this.questionTitle(input.request.question),
      mode: input.mode ?? 'agentic',
      status: 'active',
      context: this.emptyContext(),
      messageCount: 0,
      sortOrder: 0,
      archivedAt: null,
    });
  }

  async updateLatestAssistantResponse(
    conversationId: string,
    response: AgenticChatResponseDto,
  ): Promise<void> {
    await this.repository.updateLatestAssistantResponse(
      conversationId,
      response,
    );
  }

  private async resolveRecordForExchange(input: {
    requestedConversationId?: string;
    mode?: ConversationMode;
    request: AgenticChatRequestDto;
    response: AgenticChatResponseDto;
    userId?: string;
  }): Promise<ConversationRecordEntity> {
    if (input.requestedConversationId) {
      const existing = await this.repository.findOwned(
        input.requestedConversationId,
        input.userId,
      );
      if (existing) return existing;
      const existsForAnotherUser = await this.repository.findOwned(
        input.requestedConversationId,
      );
      if (existsForAnotherUser) {
        throw new NotFoundException({
          code: 'conversation_not_found',
          message: 'Conversation not found',
        });
      }
    }

    const pythonConversationId =
      input.response.conversationId ?? input.requestedConversationId;
    if (pythonConversationId) {
      const existing = await this.repository.findByPythonId(
        pythonConversationId,
        input.userId,
      );
      if (existing) return existing;
    }

    return this.repository.createConversation({
      id: randomUUID(),
      pythonConversationId: input.response.conversationId ?? null,
      userId: input.userId ?? null,
      caseId: input.request.caseId ?? null,
      title: this.questionTitle(input.request.question),
      mode: input.mode ?? 'agentic',
      status: 'active',
      context: this.emptyContext(),
      messageCount: 0,
      sortOrder: 0,
      archivedAt: null,
    });
  }

  private async getRecord(
    id: string,
    userId?: string,
  ): Promise<ConversationRecordEntity> {
    const record = await this.repository.findOwned(id, userId);
    if (!record) {
      throw new NotFoundException({
        code: 'conversation_not_found',
        message: 'Conversation not found',
      });
    }
    return record;
  }

  private toConversation(record: ConversationRecordEntity): Conversation {
    return {
      id: record.id,
      pythonConversationId: record.pythonConversationId,
      userId: record.userId,
      caseId: record.caseId,
      title: record.title,
      mode: record.mode,
      status: record.status,
      context: record.context,
      messageCount: record.messageCount,
      sortOrder: record.sortOrder ?? 0,
      createdAt: record.createdAt.toISOString(),
      updatedAt: record.updatedAt.toISOString(),
      archivedAt: record.archivedAt?.toISOString() ?? null,
    };
  }

  private toMessage(record: ConversationMessageRecord): ConversationMessage {
    return {
      id: record.id,
      conversationId: record.conversationId,
      role: record.role,
      kind: record.kind,
      applicationActionReceiptId:
        record.applicationActionReceiptId ?? undefined,
      applicationAction: record.applicationAction ?? undefined,
      text: record.text,
      attachments:
        record.attachments?.map((a) => ({
          id: a.id,
          fileId: a.id,
          name: a.name,
          mediaType: a.mediaType,
          url: `/api/chat/images/${a.id}`,
          size: a.size,
          width: a.width ?? undefined,
          height: a.height ?? undefined,
          dataUrl: a.dataUrl && a.dataUrl.length > 0 ? a.dataUrl : '',
        })) ?? undefined,
      status: record.status,
      response: record.response ?? undefined,
      error: record.error ?? undefined,
      createdAt: record.createdAt.toISOString(),
      updatedAt: record.updatedAt.toISOString(),
    };
  }

  private titleFor(record: ConversationRecordEntity, question: string): string {
    return record.messageCount === 0 && record.title === 'New visa conversation'
      ? this.questionTitle(question)
      : record.title;
  }

  private questionTitle(question: string): string {
    const normalized = question.trim().replace(/\s+/g, ' ');
    return normalized.length > 80
      ? `${normalized.slice(0, 77)}...`
      : normalized;
  }

  private contextFromResponse(
    response: AgenticChatResponseDto,
  ): ConversationContext {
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
