import { AuditLogService } from '../audit/audit-log.service';
import { CasesService } from '../cases/cases.service';
import { ConversationsService } from '../conversations/conversations.service';
import { TrafficMonitoringService } from '../monitoring/traffic-monitoring.service';
import { PythonAgentClient } from '../python/python-agent.client';
import { ChatResponseMapper } from './chat-response.mapper';
import { ChatService } from './chat.service';

describe('ChatService', () => {
  it('maps BFF conversation ids to Python conversation ids and stores the exchange', async () => {
    const conversations = new ConversationsService();
    const monitoring = new TrafficMonitoringService();
    const cases = new CasesService();
    const auditLog = new AuditLogService();
    const conversation = conversations.create();
    conversations.saveAgenticExchange({
      requestedConversationId: conversation.id,
      request: { question: 'first question' },
      response: {
        question: 'first question',
        answer: 'first answer',
        citations: [],
        retrievalCount: 0,
        conversationId: '22222222-2222-4222-8222-222222222222',
        agentState: {
          needsClarification: false,
          selectedCategories: [],
          selectedTopics: [],
          extractedFacts: {},
          missingFacts: [],
          askedMissingFacts: [],
          verificationChecks: [],
          unsupportedClaims: [],
          retryCount: 0,
          revisionCount: 0,
        },
      },
    });

    const pythonAgentClient = {
      agentic: jest.fn().mockResolvedValue({
        question: 'second question',
        answer: 'second answer',
        citations: [],
        retrieval_count: 0,
        conversation_id: '22222222-2222-4222-8222-222222222222',
        agent_state: {
          needs_clarification: false,
          selected_categories: [],
          selected_topics: [],
          extracted_facts: {},
          missing_facts: [],
          asked_missing_facts: [],
          verification_checks: [],
          unsupported_claims: [],
          retry_count: 0,
          revision_count: 0,
        },
      }),
    } as unknown as PythonAgentClient;

    const service = new ChatService(
      pythonAgentClient,
      new ChatResponseMapper(),
      conversations,
      monitoring,
      cases,
      auditLog,
    );

    const response = await service.agentic({
      question: 'second question',
      conversationId: conversation.id,
    });

    expect(pythonAgentClient.agentic).toHaveBeenCalledWith(
      expect.objectContaining({
        conversation_id: '22222222-2222-4222-8222-222222222222',
      }),
      expect.any(Object),
    );
    expect(response.conversationId).toBe(conversation.id);
    expect(conversations.getMessages(conversation.id)).toHaveLength(4);
    expect(monitoring.snapshot().chat).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ status: 'started', count: 1 }),
        expect.objectContaining({ status: 'completed', count: 1 }),
      ]),
    );
  });

  it('merges authorized case facts into the Python request and syncs extracted facts back', async () => {
    const conversations = new ConversationsService();
    const monitoring = new TrafficMonitoringService();
    const cases = new CasesService();
    const auditLog = new AuditLogService();
    const user = { id: 'user-1', roles: ['user' as const] };
    const visaCase = cases.create(user.id, {
      route: 'Student',
      nationality: 'India',
      knownFacts: { location: 'UK' },
    });
    const pythonAgentClient = {
      agentic: jest.fn().mockResolvedValue({
        question: 'Can I switch?',
        answer: 'Check the switching rules.',
        citations: [],
        retrieval_count: 1,
        conversation_id: '44444444-4444-4444-8444-444444444444',
        agent_state: {
          needs_clarification: false,
          selected_categories: ['study'],
          selected_topics: [],
          extracted_facts: { route: 'Student', stage: 'switching' },
          missing_facts: ['current leave expiry'],
          asked_missing_facts: [],
          verification_checks: [],
          unsupported_claims: [],
          retry_count: 0,
          revision_count: 0,
        },
      }),
    } as unknown as PythonAgentClient;

    const service = new ChatService(
      pythonAgentClient,
      new ChatResponseMapper(),
      conversations,
      monitoring,
      cases,
      auditLog,
    );

    await service.agentic(
      {
        question: 'Can I switch?',
        caseId: visaCase.id,
        known_facts: { location: 'London' },
      },
      { user },
    );

    expect(pythonAgentClient.agentic).toHaveBeenCalledWith(
      expect.objectContaining({
        user_id: user.id,
        known_facts: expect.objectContaining({
          route: 'Student',
          nationality: 'India',
          location: 'London',
        }),
      }),
      expect.any(Object),
    );
    expect(cases.getForUser(user.id, visaCase.id).missingFacts).toEqual([
      'current leave expiry',
    ]);
    expect(auditLog.list()).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ action: 'chat.agentic.completed' }),
      ]),
    );
  });

  it('rejects a chat request when the conversation belongs to another case', async () => {
    const conversations = new ConversationsService();
    const monitoring = new TrafficMonitoringService();
    const cases = new CasesService();
    const auditLog = new AuditLogService();
    const user = { id: 'user-1', roles: ['user' as const] };
    const firstCase = cases.create(user.id, { route: 'Student' });
    const secondCase = cases.create(user.id, { route: 'Family' });
    const conversation = conversations.create({ caseId: firstCase.id }, user.id);
    const pythonAgentClient = {
      agentic: jest.fn(),
    } as unknown as PythonAgentClient;
    const service = new ChatService(
      pythonAgentClient,
      new ChatResponseMapper(),
      conversations,
      monitoring,
      cases,
      auditLog,
    );

    await expect(service.agentic({
      question: 'Use the other case',
      conversationId: conversation.id,
      caseId: secondCase.id,
    }, { user })).rejects.toMatchObject({
      response: expect.objectContaining({ code: 'conversation_case_mismatch' }),
    });
    expect(pythonAgentClient.agentic).not.toHaveBeenCalled();
  });
});
