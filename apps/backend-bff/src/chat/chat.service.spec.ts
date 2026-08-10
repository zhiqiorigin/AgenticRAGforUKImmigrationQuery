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
    const conversation = await conversations.create();
    await conversations.saveAgenticExchange({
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
    expect(await conversations.getMessages(conversation.id)).toHaveLength(4);
    expect(monitoring.snapshot().chat).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ status: 'started', count: 1 }),
        expect.objectContaining({ status: 'completed', count: 1 }),
      ]),
    );
  });

  it('passes only authorized runtime context without confirming extracted facts', async () => {
    const conversations = new ConversationsService();
    const monitoring = new TrafficMonitoringService();
    const cases = new CasesService();
    const auditLog = new AuditLogService();
    const user = { id: 'user-1', roles: ['user' as const] };
    const visaCase = await cases.create(user.id, {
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
      },
      { user },
    );

    expect(pythonAgentClient.agentic).toHaveBeenCalledWith(
      expect.objectContaining({
        user_id: user.id,
      }),
      expect.any(Object),
    );
    const pythonRequest = (pythonAgentClient.agentic as jest.Mock).mock
      .calls[0][0] as Record<string, unknown>;
    expect(pythonRequest).not.toHaveProperty('known_facts');
    expect(pythonRequest).not.toHaveProperty('category');
    expect(pythonRequest).not.toHaveProperty('top_k');
    expect(pythonRequest).not.toHaveProperty('case_id');
    expect((await cases.getForUser(user.id, visaCase.id)).missingFacts).toEqual(
      [],
    );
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
    const firstCase = await cases.create(user.id, { route: 'Student' });
    const secondCase = await cases.create(user.id, { route: 'Family' });
    const conversation = await conversations.create(
      { caseId: firstCase.id },
      user.id,
    );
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

    await expect(
      service.agentic(
        {
          question: 'Use the other case',
          conversationId: conversation.id,
          caseId: secondCase.id,
        },
        { user },
      ),
    ).rejects.toMatchObject({
      response: expect.objectContaining({ code: 'conversation_case_mismatch' }),
    });
    expect(pythonAgentClient.agentic).not.toHaveBeenCalled();
  });

  it('relays validated events, maps the final response, and stores the exchange before final', async () => {
    const conversations = new ConversationsService();
    const monitoring = new TrafficMonitoringService();
    const cases = new CasesService();
    const auditLog = new AuditLogService();
    const stream = (async function* () {
      yield {
        schemaVersion: 'agent-event.v1' as const,
        runId: 'run-1',
        sequence: 0,
        timestamp: '2026-07-23T12:00:00.000Z',
        type: 'run_started' as const,
        label: 'Working on your question',
      };
      yield {
        schemaVersion: 'agent-event.v1' as const,
        runId: 'run-1',
        sequence: 1,
        timestamp: '2026-07-23T12:00:01.000Z',
        type: 'activity' as const,
        activityId: 'tool-1',
        kind: 'tool' as const,
        name: 'route_search' as const,
        status: 'completed' as const,
        label: 'Relevant GOV.UK guidance was checked',
      };
      yield {
        schemaVersion: 'agent-event.v1' as const,
        runId: 'run-1',
        sequence: 2,
        timestamp: '2026-07-23T12:00:02.000Z',
        type: 'final' as const,
        response: {
          question: 'Can I apply?',
          answer: 'Check the current route requirements.',
          citations: [],
          retrieval_count: 1,
          conversation_id: '55555555-5555-4555-8555-555555555555',
          agent_state: {
            needs_clarification: false,
            selected_categories: ['work-visas'],
            selected_topics: [],
            extracted_facts: {},
            missing_facts: [],
            asked_missing_facts: [],
            verification_checks: [],
            unsupported_claims: [],
            retry_count: 0,
            revision_count: 0,
            run_trace: { private: 'must not be relayed' },
            node_traces: [{ private: 'must not be relayed' }],
          },
        },
      };
    })();
    const pythonAgentClient = {
      streamAgentic: jest.fn().mockReturnValue(stream),
    } as unknown as PythonAgentClient;
    const service = new ChatService(
      pythonAgentClient,
      new ChatResponseMapper(),
      conversations,
      monitoring,
      cases,
      auditLog,
    );

    const events = [];
    for await (const event of service.streamAgentic({
      question: 'Can I apply?',
    })) {
      events.push(event);
    }

    expect(events.map((event) => event.type)).toEqual([
      'run_started',
      'activity',
      'final',
    ]);
    const final = events[2];
    expect(final).toMatchObject({
      type: 'final',
      response: {
        answer: 'Check the current route requirements.',
        retrievalCount: 1,
      },
    });
    expect(final).not.toHaveProperty('response.agentState.runTrace');
    expect(final).not.toHaveProperty('response.agentState.nodeTraces');
    const conversationId =
      final?.type === 'final' ? final.response.conversationId : undefined;
    expect(conversationId).toBeDefined();
    expect(await conversations.getMessages(conversationId)).toHaveLength(2);
    expect(monitoring.snapshot().chat).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ status: 'started', count: 1 }),
        expect.objectContaining({ status: 'completed', count: 1 }),
      ]),
    );
  });

  it('rejects a sequence gap and returns a safe upstream error', async () => {
    const conversations = new ConversationsService();
    const monitoring = new TrafficMonitoringService();
    const stream = (async function* () {
      yield {
        schemaVersion: 'agent-event.v1' as const,
        runId: 'run-1',
        sequence: 0,
        timestamp: '2026-07-23T12:00:00.000Z',
        type: 'run_started' as const,
        label: 'Working on your question',
      };
      yield {
        schemaVersion: 'agent-event.v1' as const,
        runId: 'run-1',
        sequence: 2,
        timestamp: '2026-07-23T12:00:01.000Z',
        type: 'activity' as const,
        activityId: 'stage-1',
        kind: 'stage' as const,
        name: 'understanding_question' as const,
        status: 'started' as const,
        label: 'Understanding your question',
      };
    })();
    const service = new ChatService(
      {
        streamAgentic: jest.fn().mockReturnValue(stream),
      } as unknown as PythonAgentClient,
      new ChatResponseMapper(),
      conversations,
      monitoring,
      new CasesService(),
      new AuditLogService(),
    );

    const events = [];
    for await (const event of service.streamAgentic({ question: 'Hello' })) {
      events.push(event);
    }

    expect(events.map((event) => event.type)).toEqual(['run_started', 'error']);
    expect(events[1]).toMatchObject({
      sequence: 1,
      type: 'error',
      error: {
        status: 'failed',
        code: 'upstream_error',
        retryable: true,
      },
    });
    expect(monitoring.snapshot().chat).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ status: 'upstream_error', count: 1 }),
      ]),
    );
  });

  it('accepts a resumed stream beginning immediately after its cursor', async () => {
    const conversations = new ConversationsService();
    const monitoring = new TrafficMonitoringService();
    const stream = (async function* () {
      yield {
        schemaVersion: 'agent-event.v1' as const,
        runId: 'resume-run',
        sequence: 4,
        timestamp: '2026-07-23T12:00:00.000Z',
        type: 'activity' as const,
        activityId: 'stage-1',
        kind: 'stage' as const,
        name: 'understanding_question' as const,
        status: 'completed' as const,
        label: 'Question understood',
      };
      yield {
        schemaVersion: 'agent-event.v1' as const,
        runId: 'resume-run',
        sequence: 5,
        timestamp: '2026-07-23T12:00:01.000Z',
        type: 'error' as const,
        error: {
          status: 'timed_out' as const,
          code: 'timeout' as const,
          message: 'The request timed out.',
          retryable: true,
        },
      };
    })();
    const pythonAgentClient = {
      streamAgentic: jest.fn().mockReturnValue(stream),
    } as unknown as PythonAgentClient;
    const service = new ChatService(
      pythonAgentClient,
      new ChatResponseMapper(),
      conversations,
      monitoring,
      new CasesService(),
      new AuditLogService(),
    );

    const events = [];
    for await (const event of service.streamAgentic({
      question: 'Hello',
      runId: 'resume-run',
      afterSequence: 3,
    })) {
      events.push(event);
    }

    expect(events.map((event) => event.sequence)).toEqual([4, 5]);
    expect(events.map((event) => event.type)).toEqual(['activity', 'error']);
    expect(pythonAgentClient.streamAgentic).toHaveBeenCalledWith(
      expect.objectContaining({ run_id: 'resume-run', after_sequence: 3 }),
      expect.any(Object),
    );
  });

  it('preserves a valid Python terminal error without storing an exchange', async () => {
    const conversations = new ConversationsService();
    const monitoring = new TrafficMonitoringService();
    const stream = (async function* () {
      yield {
        schemaVersion: 'agent-event.v1' as const,
        runId: 'run-1',
        sequence: 0,
        timestamp: '2026-07-23T12:00:00.000Z',
        type: 'run_started' as const,
        label: 'Working on your question',
      };
      yield {
        schemaVersion: 'agent-event.v1' as const,
        runId: 'run-1',
        sequence: 1,
        timestamp: '2026-07-23T12:00:01.000Z',
        type: 'error' as const,
        error: {
          status: 'timed_out' as const,
          code: 'timeout' as const,
          message: 'The request timed out.',
          retryable: true,
        },
      };
    })();
    const service = new ChatService(
      {
        streamAgentic: jest.fn().mockReturnValue(stream),
      } as unknown as PythonAgentClient,
      new ChatResponseMapper(),
      conversations,
      monitoring,
      new CasesService(),
      new AuditLogService(),
    );

    const events = [];
    for await (const event of service.streamAgentic({ question: 'Hello' })) {
      events.push(event);
    }

    expect(events[1]).toMatchObject({
      type: 'error',
      error: { code: 'timeout' },
    });
    expect((await conversations.list()).total).toBe(0);
    expect(monitoring.snapshot().chat).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ status: 'timeout', count: 1 }),
      ]),
    );
  });

  it('validates, forwards, and persists chat image attachments', async () => {
    const conversations = new ConversationsService();
    const png = Buffer.from(
      'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=',
      'base64',
    );
    const attachment = {
      id: '11111111-1111-4111-8111-111111111111',
      name: 'visa.png',
      mediaType: 'image/png' as const,
      dataUrl: `data:image/png;base64,${png.toString('base64')}`,
      size: png.byteLength,
      width: 1,
      height: 1,
    };
    const pythonAgentClient = {
      agentic: jest.fn().mockResolvedValue({
        question: 'What is shown?',
        answer: 'The image is readable.',
        citations: [],
        retrieval_count: 0,
        conversation_id: '77777777-7777-4777-8777-777777777777',
        agent_state: {
          mode: 'vision',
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
      new TrafficMonitoringService(),
      new CasesService(),
      new AuditLogService(),
    );

    const response = await service.agentic({
      question: 'What is shown?',
      attachments: [attachment],
    });

    expect(pythonAgentClient.agentic).toHaveBeenCalledWith(
      expect.objectContaining({
        image_attachments: [
          expect.objectContaining({
            id: attachment.id,
            media_type: 'image/png',
            data_url: attachment.dataUrl,
          }),
        ],
      }),
      expect.any(Object),
    );
    const messages = await conversations.getMessages(response.conversationId!);
    expect(messages[0].attachments).toEqual([
      {
        ...attachment,
        fileId: attachment.id,
        url: `/api/chat/images/${attachment.id}`,
        dataUrl: '',
      },
    ]);
  });

  it('rejects an attachment whose declared size does not match its data', async () => {
    const service = new ChatService(
      { agentic: jest.fn() } as unknown as PythonAgentClient,
      new ChatResponseMapper(),
      new ConversationsService(),
      new TrafficMonitoringService(),
      new CasesService(),
      new AuditLogService(),
    );
    await expect(
      service.agentic({
        question: 'Read this',
        attachments: [
          {
            id: '11111111-1111-4111-8111-111111111111',
            name: 'bad.png',
            mediaType: 'image/png',
            dataUrl: 'data:image/png;base64,AQ==',
            size: 2,
          },
        ],
      }),
    ).rejects.toMatchObject({
      response: expect.objectContaining({ code: 'invalid_image_attachment' }),
    });
  });
});
