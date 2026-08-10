import { BadRequestException, NotFoundException } from '@nestjs/common';
import { ConversationsService } from './conversations.service';

describe('ConversationsService', () => {
  let service: ConversationsService;

  beforeEach(() => {
    service = new ConversationsService();
  });

  it('creates, lists, updates, and reads conversations', async () => {
    const conversation = await service.create({
      title: 'Student visa',
      mode: 'agentic',
    });

    expect(conversation.title).toBe('Student visa');
    expect((await service.list()).items).toHaveLength(1);
    expect((await service.get(conversation.id)).id).toBe(conversation.id);

    const updated = await service.update(conversation.id, {
      title: 'Updated title',
    });
    expect(updated.title).toBe('Updated title');
  });

  it('stores a user and assistant message for an agentic exchange', async () => {
    const conversation = await service.create();

    const saved = await service.saveAgenticExchange({
      requestedConversationId: conversation.id,
      mode: 'agentic',
      request: {
        question: 'Can I switch to a Skilled Worker visa?',
      },
      response: {
        question: 'Can I switch to a Skilled Worker visa?',
        answer: 'You may be able to switch if you meet the requirements.',
        citations: [],
        retrievalCount: 0,
        conversationId: '11111111-1111-4111-8111-111111111111',
        agentState: {
          needsClarification: false,
          selectedCategories: ['work'],
          selectedTopics: [],
          extractedFacts: { route: 'Skilled Worker' },
          missingFacts: ['current visa'],
          askedMissingFacts: [],
          verificationChecks: [],
          unsupportedClaims: [],
          retryCount: 0,
          revisionCount: 0,
        },
      },
    });

    expect(saved.id).toBe(conversation.id);
    expect(saved.pythonConversationId).toBe(
      '11111111-1111-4111-8111-111111111111',
    );
    expect(saved.messageCount).toBe(2);
    expect(saved.context.knownFacts).toEqual({ route: 'Skilled Worker' });
    const messages = await service.getMessages(conversation.id);
    expect(messages.map(({ role, text }) => ({ role, text }))).toEqual([
      {
        role: 'user',
        text: 'Can I switch to a Skilled Worker visa?',
      },
      {
        role: 'assistant',
        text: 'You may be able to switch if you meet the requirements.',
      },
    ]);
    expect(messages[1].response?.answer).toBe(
      'You may be able to switch if you meet the requirements.',
    );
  });

  it('does not pass a new local BFF conversation id to Python before it is mapped', async () => {
    const conversation = await service.create();

    expect(
      await service.resolvePythonConversationId(conversation.id),
    ).toBeUndefined();
    expect(
      await service.resolvePythonConversationId(
        '33333333-3333-4333-8333-333333333333',
      ),
    ).toBeUndefined();
  });

  it('throws for missing conversations', async () => {
    await expect(service.get('missing')).rejects.toThrow(NotFoundException);
  });

  it('does not expose a conversation to a different user', async () => {
    const conversation = await service.create({}, 'user-1');

    await expect(service.get(conversation.id, 'user-2')).rejects.toThrow(
      NotFoundException,
    );
    await expect(
      service.getMessages(conversation.id, 'user-2'),
    ).rejects.toThrow(NotFoundException);
    await expect(
      service.update(conversation.id, { title: 'Changed' }, 'user-2'),
    ).rejects.toThrow(NotFoundException);
    await expect(service.delete(conversation.id, 'user-2')).rejects.toThrow(
      NotFoundException,
    );
    expect(
      await service.resolvePythonConversationId(conversation.id, 'user-2'),
    ).toBeUndefined();
  });

  it('persists a user-owned conversation order and permanently deletes a conversation', async () => {
    const first = await service.create({ title: 'First' }, 'user-1');
    const second = await service.create({ title: 'Second' }, 'user-1');

    await service.reorder({ orderedIds: [second.id, first.id] }, 'user-1');
    expect(
      (await service.list({}, 'user-1')).items.map((item) => item.id),
    ).toEqual([second.id, first.id]);

    await expect(service.delete(second.id, 'user-1')).resolves.toEqual({
      deleted: true,
      id: second.id,
    });
    await expect(service.get(second.id, 'user-1')).rejects.toThrow(
      NotFoundException,
    );
    expect(
      (await service.list({}, 'user-1')).items.map((item) => item.id),
    ).toEqual([first.id]);
  });

  it('rejects reordering conversations outside the current user scope', async () => {
    const owned = await service.create({ title: 'Owned' }, 'user-1');
    const foreign = await service.create({ title: 'Foreign' }, 'user-2');

    await expect(
      service.reorder({ orderedIds: [owned.id, foreign.id] }, 'user-1'),
    ).rejects.toThrow(NotFoundException);
  });

  it('rejects using a conversation with a different case context', async () => {
    const conversation = await service.create({ caseId: 'case-1' }, 'user-1');

    await expect(
      service.assertCaseBinding(conversation.id, 'case-1', 'user-1'),
    ).resolves.toBeUndefined();
    await expect(
      service.assertCaseBinding(conversation.id, 'case-2', 'user-1'),
    ).rejects.toThrow(BadRequestException);
    await expect(
      service.assertCaseBinding(conversation.id, undefined, 'user-1'),
    ).resolves.toBeUndefined();
  });
});
