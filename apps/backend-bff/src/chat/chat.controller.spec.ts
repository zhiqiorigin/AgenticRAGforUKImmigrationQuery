import { EventEmitter } from 'events';
import type { Response } from 'express';
import { TrafficMonitoringService } from '../monitoring/traffic-monitoring.service';
import { ChatController } from './chat.controller';
import { ChatService } from './chat.service';

function responseDouble() {
  const emitter = new EventEmitter();
  const writes: string[] = [];
  const response = Object.assign(emitter, {
    writableEnded: false,
    status: jest.fn().mockReturnThis(),
    setHeader: jest.fn(),
    flushHeaders: jest.fn(),
    write: jest.fn((value: string) => {
      writes.push(value);
      return true;
    }),
    end: jest.fn(function (this: { writableEnded: boolean }) {
      this.writableEnded = true;
    }),
  }) as unknown as Response;
  return { response, emitter, writes };
}

describe('ChatController stream relay', () => {
  it('writes only the real v1 events returned by ChatService', async () => {
    const chatService = {
      saveCancelledStreamExchange: jest.fn(),
      streamAgentic: jest.fn().mockReturnValue(
        (async function* () {
          yield {
            schemaVersion: 'agent-event.v1',
            runId: 'run-1',
            sequence: 0,
            timestamp: '2026-07-23T12:00:00.000Z',
            type: 'run_started',
            label: 'Working on your question',
          };
          yield {
            schemaVersion: 'agent-event.v1',
            runId: 'run-1',
            sequence: 1,
            timestamp: '2026-07-23T12:00:01.000Z',
            type: 'error',
            error: {
              status: 'failed',
              code: 'upstream_error',
              message: 'The assistant could not complete this request.',
              retryable: true,
            },
          };
        })(),
      ),
    } as unknown as ChatService;
    const monitoring = new TrafficMonitoringService();
    const controller = new ChatController(chatService, monitoring);
    const { response, writes } = responseDouble();

    await controller.streamAgentic(
      { question: 'Hello' },
      { id: 'dev-user', roles: ['user'] },
      response,
    );

    expect(writes).toHaveLength(3);
    expect(writes[0]).toBe(': connected\n\n');
    expect(writes[1]).toContain('id: 0');
    expect(writes[2]).toContain('id: 1');
    expect(writes.join('')).toContain('"type":"run_started"');
    expect(writes.join('')).toContain('"type":"error"');
    expect(writes.join('')).not.toContain('"type":"progress"');
    expect(writes.join('')).not.toContain('"type":"done"');
    expect(chatService.saveCancelledStreamExchange).not.toHaveBeenCalled();
  });

  it('continues consuming the stream when client disconnects, saves cancelled with partial text if no final', async () => {
    const chatService = {
      saveCancelledStreamExchange: jest.fn().mockResolvedValue(undefined),
      streamAgentic: jest.fn().mockReturnValue(
        (async function* () {
          yield {
            schemaVersion: 'agent-event.v1',
            runId: 'run-1',
            sequence: 0,
            timestamp: '2026-07-23T12:00:00.000Z',
            type: 'run_started',
            label: 'Working on your question',
          };
          yield {
            schemaVersion: 'agent-event.v1',
            runId: 'run-1',
            sequence: 1,
            timestamp: '2026-07-23T12:00:01.000Z',
            type: 'answer_delta',
            delta: 'partial answer',
            offset: 0,
          };
          // Let the close event fire before the next event
          await new Promise((resolve) => setImmediate(resolve));
          yield {
            schemaVersion: 'agent-event.v1',
            runId: 'run-1',
            sequence: 2,
            timestamp: '2026-07-23T12:00:02.000Z',
            type: 'error',
            error: {
              status: 'failed',
              code: 'upstream_error',
              message: 'The assistant could not complete this request.',
              retryable: true,
            },
          };
        })(),
      ),
    } as unknown as ChatService;
    const monitoring = new TrafficMonitoringService();
    const controller = new ChatController(chatService, monitoring);
    const { response, emitter, writes } = responseDouble();

    const relay = controller.streamAgentic(
      { question: 'Hello' },
      { id: 'dev-user', roles: ['user'] },
      response,
    );
    await new Promise((resolve) => setImmediate(resolve));
    emitter.emit('close');
    await relay;

    // Only the first events (before close) were written
    expect(writes.filter((w) => w.includes('run_started'))).toHaveLength(1);
    expect(writes.filter((w) => w.includes('answer_delta'))).toHaveLength(1);
    expect(monitoring.snapshot().chat).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ status: 'client_disconnect', count: 1 }),
      ]),
    );
    // No final → save cancelled with accumulated partial text
    expect(chatService.saveCancelledStreamExchange).toHaveBeenCalledTimes(1);
    expect(chatService.saveCancelledStreamExchange).toHaveBeenCalledWith(
      expect.any(Object),
      expect.any(Object),
      'partial answer',
    );
  });

  it('does not save cancelled exchange when final event was received', async () => {
    const chatService = {
      saveCancelledStreamExchange: jest.fn().mockResolvedValue(undefined),
      streamAgentic: jest.fn().mockReturnValue(
        (async function* () {
          yield {
            schemaVersion: 'agent-event.v1',
            runId: 'run-1',
            sequence: 0,
            timestamp: '2026-07-23T12:00:00.000Z',
            type: 'run_started',
            label: 'Working on your question',
          };
          yield {
            schemaVersion: 'agent-event.v1',
            runId: 'run-1',
            sequence: 1,
            timestamp: '2026-07-23T12:00:01.000Z',
            type: 'final',
            response: {
              answer: 'done',
              citations: [],
              retrievalCount: 0,
              agentState: {
                needsClarification: false,
                selectedCategories: [],
                selectedTopics: [],
                missingFacts: [],
                askedMissingFacts: [],
                verificationChecks: [],
                unsupportedClaims: [],
                retryCount: 0,
                revisionCount: 0,
                extractedFacts: {},
              },
              question: 'Hello',
            },
          };
        })(),
      ),
    } as unknown as ChatService;
    const monitoring = new TrafficMonitoringService();
    const controller = new ChatController(chatService, monitoring);
    const { response, emitter } = responseDouble();

    const relay = controller.streamAgentic(
      { question: 'Hello' },
      { id: 'dev-user', roles: ['user'] },
      response,
    );
    await new Promise((resolve) => setImmediate(resolve));
    emitter.emit('close');
    await relay;

    expect(chatService.saveCancelledStreamExchange).not.toHaveBeenCalled();
  });

  it('accumulates answer_delta text and passes it to saveCancelledStreamExchange', async () => {
    const chatService = {
      saveCancelledStreamExchange: jest.fn().mockResolvedValue(undefined),
      streamAgentic: jest.fn().mockReturnValue(
        (async function* () {
          yield {
            schemaVersion: 'agent-event.v1',
            runId: 'run-1',
            sequence: 0,
            timestamp: '2026-07-23T12:00:00.000Z',
            type: 'run_started',
            label: 'Working on your question',
          };
          yield {
            schemaVersion: 'agent-event.v1',
            runId: 'run-1',
            sequence: 1,
            timestamp: '2026-07-23T12:00:01.000Z',
            type: 'answer_delta',
            delta: 'Hello',
            offset: 0,
          };
          yield {
            schemaVersion: 'agent-event.v1',
            runId: 'run-1',
            sequence: 2,
            timestamp: '2026-07-23T12:00:02.000Z',
            type: 'answer_delta',
            delta: ' world',
            offset: 5,
          };
          await new Promise((resolve) => setImmediate(resolve));
          yield {
            schemaVersion: 'agent-event.v1',
            runId: 'run-1',
            sequence: 3,
            timestamp: '2026-07-23T12:00:03.000Z',
            type: 'error',
            error: {
              status: 'failed',
              code: 'upstream_error',
              message: 'Stream failed.',
              retryable: false,
            },
          };
        })(),
      ),
    } as unknown as ChatService;
    const monitoring = new TrafficMonitoringService();
    const controller = new ChatController(chatService, monitoring);
    const { response, emitter } = responseDouble();

    const relay = controller.streamAgentic(
      { question: 'Hello' },
      { id: 'dev-user', roles: ['user'] },
      response,
    );
    await new Promise((resolve) => setImmediate(resolve));
    emitter.emit('close');
    await relay;

    expect(chatService.saveCancelledStreamExchange).toHaveBeenCalledWith(
      expect.any(Object),
      expect.any(Object),
      'Hello world',
    );
  });

  it('writes heartbeat comments while an Agent stream is active', async () => {
    let releaseStream!: () => void;
    const streamReleased = new Promise<void>((resolve) => {
      releaseStream = resolve;
    });
    const chatService = {
      saveCancelledStreamExchange: jest.fn(),
      streamAgentic: jest.fn().mockReturnValue(
        (async function* () {
          yield {
            schemaVersion: 'agent-event.v1',
            runId: 'run-1',
            sequence: 0,
            timestamp: '2026-07-23T12:00:00.000Z',
            type: 'run_started',
            label: 'Working on your question',
          };
          await streamReleased;
          yield {
            schemaVersion: 'agent-event.v1',
            runId: 'run-1',
            sequence: 1,
            timestamp: '2026-07-23T12:00:01.000Z',
            type: 'error',
            error: {
              status: 'failed',
              code: 'upstream_error',
              message: 'The assistant could not complete this request.',
              retryable: true,
            },
          };
        })(),
      ),
    } as unknown as ChatService;
    const monitoring = new TrafficMonitoringService();
    const controller = new ChatController(chatService, monitoring);
    const { response, writes } = responseDouble();
    let heartbeatCallback: (() => void) | undefined;
    const interval = jest.spyOn(global, 'setInterval').mockImplementation(((
      callback: () => void,
    ) => {
      heartbeatCallback = callback;
      return 1 as unknown as NodeJS.Timeout;
    }) as typeof setInterval);

    const relay = controller.streamAgentic(
      { question: 'Hello' },
      { id: 'dev-user', roles: ['user'] },
      response,
    );
    await new Promise((resolve) => setImmediate(resolve));
    heartbeatCallback?.();
    releaseStream();
    await relay;

    expect(writes).toContain(': connected\n\n');
    expect(writes).toContain(': heartbeat\n\n');
    interval.mockRestore();
  });
});
