import { BadRequestException, NotFoundException } from '@nestjs/common';
import { ConversationsService } from './conversations.service';

describe('ConversationsService', () => {
  let service: ConversationsService;

  beforeEach(() => {
    service = new ConversationsService();
  });

  it('creates, lists, updates, and reads conversations', () => {
    const conversation = service.create({ title: 'Student visa', mode: 'agentic' });

    expect(conversation.title).toBe('Student visa');
    expect(service.list().items).toHaveLength(1);
    expect(service.get(conversation.id).id).toBe(conversation.id);

    const updated = service.update(conversation.id, { title: 'Updated title' });
    expect(updated.title).toBe('Updated title');
  });

  it('stores a user and assistant message for an agentic exchange', () => {
    const conversation = service.create();

    const saved = service.saveAgenticExchange({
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
    expect(saved.pythonConversationId).toBe('11111111-1111-4111-8111-111111111111');
    expect(saved.messageCount).toBe(2);
    expect(saved.context.knownFacts).toEqual({ route: 'Skilled Worker' });
    expect(service.getMessages(conversation.id)).toHaveLength(2);
  });

  it('does not pass a new local BFF conversation id to Python before it is mapped', () => {
    const conversation = service.create();

    expect(service.resolvePythonConversationId(conversation.id)).toBeUndefined();
    expect(
      service.resolvePythonConversationId('33333333-3333-4333-8333-333333333333'),
    ).toBeUndefined();
  });

  it('throws for missing conversations', () => {
    expect(() => service.get('missing')).toThrow(NotFoundException);
  });

  it('does not expose a conversation to a different user', () => {
    const conversation = service.create({}, 'user-1');

    expect(() => service.get(conversation.id, 'user-2')).toThrow(
      NotFoundException,
    );
    expect(() => service.getMessages(conversation.id, 'user-2')).toThrow(
      NotFoundException,
    );
    expect(() =>
      service.update(conversation.id, { title: 'Changed' }, 'user-2'),
    ).toThrow(NotFoundException);
    expect(
      service.resolvePythonConversationId(conversation.id, 'user-2'),
    ).toBeUndefined();
  });

  it('rejects using a conversation with a different case context', () => {
    const conversation = service.create({ caseId: 'case-1' }, 'user-1');

    expect(() => service.assertCaseBinding(conversation.id, 'case-1', 'user-1')).not.toThrow();
    expect(() => service.assertCaseBinding(conversation.id, 'case-2', 'user-1')).toThrow(
      BadRequestException,
    );
    expect(() => service.assertCaseBinding(conversation.id, undefined, 'user-1')).toThrow(
      BadRequestException,
    );
  });
});
