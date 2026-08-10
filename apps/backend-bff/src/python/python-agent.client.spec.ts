import { PythonBackendClient } from './python-backend.client';
import { PythonAgentClient } from './python-agent.client';

describe('PythonAgentClient', () => {
  it('uses the Python agentic endpoint for non-streaming queries', async () => {
    const backend = {
      post: jest.fn().mockResolvedValue({ answer: 'ok' }),
    } as unknown as PythonBackendClient;
    const client = new PythonAgentClient(backend);

    await expect(client.agentic({ question: 'q' })).resolves.toEqual({
      answer: 'ok',
    });
    expect(backend.post).toHaveBeenCalledWith(
      '/api/chat/agentic',
      {
        question: 'q',
      },
      {},
    );
  });

  it('uses the Python agentic stream endpoint and validates public events', async () => {
    const stream = (async function* () {
      yield {
        schemaVersion: 'agent-event.v1',
        runId: 'run-1',
        sequence: 0,
        timestamp: '2026-07-23T12:00:00.000Z',
        type: 'run_started',
        label: 'Working on your question',
      };
    })();
    const backend = {
      stream: jest.fn().mockReturnValue(stream),
    } as unknown as PythonBackendClient;
    const client = new PythonAgentClient(backend);

    const events = [];
    for await (const event of client.streamAgentic({ question: 'q' })) {
      events.push(event);
    }

    expect(events).toHaveLength(1);
    expect(events[0]).toMatchObject({
      schemaVersion: 'agent-event.v1',
      type: 'run_started',
    });
    expect(backend.stream).toHaveBeenCalledWith(
      '/api/chat/agentic/stream',
      {
        question: 'q',
      },
      {},
    );
  });

  it('accepts activity events with a null detail from the Python API', async () => {
    const stream = (async function* () {
      yield {
        schemaVersion: 'agent-event.v1',
        runId: 'run-1',
        sequence: 1,
        timestamp: '2026-07-23T12:00:00.000Z',
        type: 'activity',
        activityId: 'stage-scope-1',
        kind: 'stage',
        name: 'scope_check',
        status: 'started',
        label: 'Checking the request scope',
        detail: null,
      };
    })();
    const backend = {
      stream: jest.fn().mockReturnValue(stream),
    } as unknown as PythonBackendClient;
    const client = new PythonAgentClient(backend);

    const events = [];
    for await (const event of client.streamAgentic({ question: 'q' })) {
      events.push(event);
    }

    expect(events).toHaveLength(1);
    expect(events[0]).toMatchObject({
      type: 'activity',
      detail: null,
    });
  });

  it('rejects private or unstructured fields from the Python stream', async () => {
    const stream = (async function* () {
      yield {
        schemaVersion: 'agent-event.v1',
        runId: 'run-1',
        sequence: 1,
        timestamp: '2026-07-23T12:00:00.000Z',
        type: 'activity',
        activityId: 'tool-1',
        kind: 'tool',
        name: 'route_search',
        status: 'started',
        label: 'Searching GOV.UK guidance',
        data: { query: 'private query' },
      };
    })();
    const backend = {
      stream: jest.fn().mockReturnValue(stream),
    } as unknown as PythonBackendClient;
    const client = new PythonAgentClient(backend);

    await expect(
      (async () => {
        for await (const _event of client.streamAgentic({ question: 'q' })) {
          // Iteration performs boundary validation.
        }
      })(),
    ).rejects.toThrow('Invalid public Agent event payload');
  });

  it('accepts structured public thinking without raw tool or prompt data', async () => {
    const stream = (async function* () {
      yield {
        schemaVersion: 'agent-event.v1',
        runId: 'run-1',
        sequence: 1,
        timestamp: '2026-07-23T12:00:00.000Z',
        type: 'thinking.delta',
        stepId: 'thinking-1',
        iteration: 1,
        summaryKind: 'evidence_gap',
        delta: 'Checking the current Student visa document requirements.',
        isFinal: false,
      };
    })();
    const backend = {
      stream: jest.fn().mockReturnValue(stream),
    } as unknown as PythonBackendClient;
    const client = new PythonAgentClient(backend);

    const events = [];
    for await (const event of client.streamAgentic({ question: 'q' })) {
      events.push(event);
    }

    expect(events[0]).toMatchObject({
      type: 'thinking.delta',
      summaryKind: 'evidence_gap',
    });
  });
});
