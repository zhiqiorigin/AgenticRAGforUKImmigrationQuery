import { BadGatewayException, GatewayTimeoutException } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { TrafficMonitoringService } from '../monitoring/traffic-monitoring.service';
import { PythonBackendClient } from './python-backend.client';

describe('PythonBackendClient', () => {
  let client: PythonBackendClient;
  let fetchMock: jest.Mock;
  let monitoring: TrafficMonitoringService;

  beforeEach(() => {
    jest.useRealTimers();
    fetchMock = jest.fn();
    global.fetch = fetchMock;
    monitoring = new TrafficMonitoringService();
    client = new PythonBackendClient(
      {
        get: (key: string) => {
          if (key === 'PYTHON_BACKEND_URL') {
            return 'http://python.test/';
          }
          if (key === 'PYTHON_BACKEND_TIMEOUT_MS') {
            return '50';
          }
          return undefined;
        },
      } as unknown as ConfigService,
      monitoring,
    );
  });

  it('sends JSON requests to the configured Python backend', async () => {
    fetchMock.mockResolvedValue(
      new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { 'content-type': 'application/json' },
      }),
    );

    await expect(
      client.post('/api/chat/agentic', { question: 'q' }),
    ).resolves.toEqual({
      ok: true,
    });
    expect(fetchMock).toHaveBeenCalledWith(
      'http://python.test/api/chat/agentic',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ question: 'q' }),
      }),
    );
    expect(monitoring.snapshot().upstream[0]).toMatchObject({
      operation: 'POST /api/chat/agentic',
      count: 1,
      errorCount: 0,
    });
  });

  it('maps non-2xx responses to a stable upstream error', async () => {
    fetchMock.mockResolvedValue(
      new Response(JSON.stringify({ detail: 'failed' }), {
        status: 500,
        headers: { 'content-type': 'application/json' },
      }),
    );

    await expect(client.get('/api/health')).rejects.toBeInstanceOf(
      BadGatewayException,
    );
  });

  it('maps timeout aborts to GatewayTimeoutException', async () => {
    jest.useFakeTimers();
    fetchMock.mockImplementation(
      (_url: string, init: RequestInit) =>
        new Promise((_resolve, reject) => {
          init.signal?.addEventListener('abort', () => {
            const error = new Error('aborted');
            error.name = 'AbortError';
            reject(error);
          });
        }),
    );

    const promise = client.get('/api/slow');
    jest.advanceTimersByTime(60);

    await expect(promise).rejects.toBeInstanceOf(GatewayTimeoutException);
    jest.useRealTimers();
  });

  it('parses SSE data frames from stream responses', async () => {
    const body = new ReadableStream<Uint8Array>({
      start(controller) {
        const encoder = new TextEncoder();
        controller.enqueue(
          encoder.encode('data: {"type":"lifecycle","name":"started"}\n\n'),
        );
        controller.enqueue(encoder.encode('data: {"type":"done"}\n\n'));
        controller.close();
      },
    });
    fetchMock.mockResolvedValue(
      new Response(body, {
        status: 200,
        headers: { 'content-type': 'text/event-stream' },
      }),
    );

    const events = [];
    for await (const event of client.stream('/api/chat/agentic/stream', {
      question: 'q',
    })) {
      events.push(event);
    }

    expect(events).toEqual([
      { type: 'lifecycle', name: 'started' },
      { type: 'done' },
    ]);
  });
});
