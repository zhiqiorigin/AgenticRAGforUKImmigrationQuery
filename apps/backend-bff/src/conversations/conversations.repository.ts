import { Injectable } from '@nestjs/common';
import type { AgenticChatResponseDto } from '../chat/dto/chat-response.dto';
import { InjectRepository } from '@nestjs/typeorm';
import { DataSource, In, Repository } from 'typeorm';
import {
  ConversationMessageRecord,
  ConversationRecordEntity,
  ConversationStatus,
} from './entities/conversation.entity';

export interface ConversationsPersistence {
  createConversation(
    values: Partial<ConversationRecordEntity>,
  ): ConversationRecordEntity;
  saveConversation(
    record: ConversationRecordEntity,
  ): Promise<ConversationRecordEntity>;
  findOwned(
    id: string,
    userId?: string,
  ): Promise<ConversationRecordEntity | null>;
  findByPythonId(
    pythonConversationId: string,
    userId?: string,
  ): Promise<ConversationRecordEntity | null>;
  list(
    status: ConversationStatus,
    limit: number,
    offset: number,
    userId?: string,
  ): Promise<[ConversationRecordEntity[], number]>;
  getMessages(id: string): Promise<ConversationMessageRecord[]>;
  saveExchange(
    conversation: ConversationRecordEntity,
    messages: ConversationMessageRecord[],
  ): Promise<ConversationRecordEntity>;
  updateLatestAssistantResponse(
    conversationId: string,
    response: AgenticChatResponseDto,
  ): Promise<void>;
  reorderOwned(orderedIds: string[], userId?: string): Promise<boolean>;
  deleteOwned(id: string, userId?: string): Promise<boolean>;
}

@Injectable()
export class ConversationsRepository implements ConversationsPersistence {
  constructor(
    @InjectRepository(ConversationRecordEntity)
    private readonly conversations: Repository<ConversationRecordEntity>,
    @InjectRepository(ConversationMessageRecord)
    private readonly messages: Repository<ConversationMessageRecord>,
    private readonly dataSource: DataSource,
  ) {}

  createConversation(values: Partial<ConversationRecordEntity>) {
    return this.conversations.create(values);
  }

  saveConversation(record: ConversationRecordEntity) {
    return this.conversations.save(record);
  }

  findOwned(id: string, userId?: string) {
    return this.conversations.findOne({
      where: userId ? { id, userId } : { id },
    });
  }

  findByPythonId(pythonConversationId: string, userId?: string) {
    return this.conversations.findOne({
      where: userId
        ? { pythonConversationId, userId }
        : { pythonConversationId },
    });
  }

  list(
    status: ConversationStatus,
    limit: number,
    offset: number,
    userId?: string,
  ) {
    const query = this.conversations
      .createQueryBuilder('conversation')
      .where('conversation.status = :status', { status });
    if (userId) query.andWhere('conversation.userId = :userId', { userId });
    return query
      .orderBy('conversation.sortOrder', 'ASC')
      .addOrderBy('conversation.updatedAt', 'DESC')
      .take(limit)
      .skip(offset)
      .getManyAndCount();
  }

  reorderOwned(orderedIds: string[], userId?: string) {
    return this.dataSource.transaction(async (manager) => {
      const records = await manager.find(ConversationRecordEntity, {
        where: userId
          ? { id: In(orderedIds), userId, status: 'active' }
          : { id: In(orderedIds), status: 'active' },
      });
      if (records.length !== orderedIds.length) return false;
      const byId = new Map(records.map((record) => [record.id, record]));
      await manager.save(
        ConversationRecordEntity,
        orderedIds.map((id, index) => {
          const record = byId.get(id)!;
          record.sortOrder = index + 1;
          return record;
        }),
      );
      return true;
    });
  }

  async deleteOwned(id: string, userId?: string) {
    const result = await this.conversations.delete(
      userId ? { id, userId } : { id },
    );
    return result.affected === 1;
  }

  getMessages(id: string) {
    return this.messages.find({
      where: { conversationId: id },
      order: { createdAt: 'ASC' },
    });
  }

  saveExchange(
    conversation: ConversationRecordEntity,
    messages: ConversationMessageRecord[],
  ) {
    return this.dataSource.transaction(async (manager) => {
      const saved = await manager.save(ConversationRecordEntity, conversation);
      await manager.save(ConversationMessageRecord, messages);
      return saved;
    });
  }

  async updateLatestAssistantResponse(
    conversationId: string,
    response: AgenticChatResponseDto,
  ) {
    const latest = await this.messages.findOne({
      where: { conversationId, role: 'assistant' },
      order: { createdAt: 'DESC' },
    });
    if (!latest) return;
    latest.response = response;
    latest.text = response.answer;
    await this.messages.save(latest);
  }
}

export class InMemoryConversationsPersistence
  implements ConversationsPersistence
{
  private readonly conversations = new Map<string, ConversationRecordEntity>();
  private readonly messages = new Map<string, ConversationMessageRecord[]>();

  createConversation(values: Partial<ConversationRecordEntity>) {
    return Object.assign(new ConversationRecordEntity(), values);
  }

  async saveConversation(record: ConversationRecordEntity) {
    const now = new Date();
    record.createdAt ??= now;
    record.updatedAt = now;
    this.conversations.set(record.id, record);
    return record;
  }

  async findOwned(id: string, userId?: string) {
    const record = this.conversations.get(id);
    return record && (!userId || record.userId === userId) ? record : null;
  }

  async findByPythonId(pythonConversationId: string, userId?: string) {
    return (
      [...this.conversations.values()].find(
        (record) =>
          record.pythonConversationId === pythonConversationId &&
          (!userId || record.userId === userId),
      ) ?? null
    );
  }

  async list(
    status: ConversationStatus,
    limit: number,
    offset: number,
    userId?: string,
  ): Promise<[ConversationRecordEntity[], number]> {
    const records = [...this.conversations.values()]
      .filter((record) => record.status === status)
      .filter((record) => !userId || record.userId === userId)
      .sort(
        (a, b) =>
          (a.sortOrder ?? 0) - (b.sortOrder ?? 0) ||
          b.updatedAt.getTime() - a.updatedAt.getTime(),
      );
    return [records.slice(offset, offset + limit), records.length];
  }

  async getMessages(id: string) {
    return [...(this.messages.get(id) ?? [])].sort(
      (a, b) => a.createdAt.getTime() - b.createdAt.getTime(),
    );
  }

  async saveExchange(
    conversation: ConversationRecordEntity,
    messages: ConversationMessageRecord[],
  ) {
    await this.saveConversation(conversation);
    const now = new Date();
    const existing = this.messages.get(conversation.id) ?? [];
    for (const message of messages) {
      message.createdAt ??= now;
      message.updatedAt ??= now;
    }
    this.messages.set(conversation.id, [...existing, ...messages]);
    return conversation;
  }

  async updateLatestAssistantResponse(
    conversationId: string,
    response: AgenticChatResponseDto,
  ) {
    const messages = this.messages.get(conversationId) ?? [];
    const latest = [...messages]
      .reverse()
      .find((message) => message.role === 'assistant');
    if (!latest) return;
    latest.response = response;
    latest.text = response.answer;
    latest.updatedAt = new Date();
  }

  async reorderOwned(orderedIds: string[], userId?: string) {
    const records = orderedIds.map((id) => this.conversations.get(id));
    if (
      records.some(
        (record) =>
          !record ||
          record.status !== 'active' ||
          (userId && record.userId !== userId),
      )
    ) {
      return false;
    }
    records.forEach((record, index) => {
      record!.sortOrder = index + 1;
    });
    return true;
  }

  async deleteOwned(id: string, userId?: string) {
    const record = this.conversations.get(id);
    if (!record || (userId && record.userId !== userId)) return false;
    this.conversations.delete(id);
    this.messages.delete(id);
    return true;
  }
}
