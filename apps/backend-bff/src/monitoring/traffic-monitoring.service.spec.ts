import { TrafficMonitoringService } from './traffic-monitoring.service';

describe('TrafficMonitoringService', () => {
  it('records route traffic, errors, latency, and recent requests', () => {
    const service = new TrafficMonitoringService();

    service.recordHttpRequest({
      method: 'POST',
      path: '/api/chat/agentic',
      statusCode: 200,
      durationMs: 100,
      ok: true,
    });
    service.recordHttpRequest({
      method: 'POST',
      path: '/api/chat/agentic',
      statusCode: 502,
      durationMs: 300,
      ok: false,
    });

    const snapshot = service.snapshot();

    expect(snapshot.totalRequests).toBe(2);
    expect(snapshot.totalErrors).toBe(1);
    expect(snapshot.errorRate).toBe(0.5);
    expect(snapshot.routes[0]).toMatchObject({
      method: 'POST',
      path: '/api/chat/agentic',
      count: 2,
      errorCount: 1,
      avgDurationMs: 200,
      maxDurationMs: 300,
      errorRate: 0.5,
    });
    expect(snapshot.recentRequests).toHaveLength(2);
  });

  it('records chat lifecycle and Python upstream outcomes', () => {
    const service = new TrafficMonitoringService();

    service.recordChatLifecycle('started');
    service.recordChatLifecycle('completed');
    service.recordPythonUpstream({
      operation: 'POST /api/chat/agentic',
      statusCode: 200,
      durationMs: 250,
      outcome: 'completed',
    });
    service.recordPythonUpstream({
      operation: 'POST /api/chat/agentic',
      statusCode: 504,
      durationMs: 30000,
      outcome: 'timeout',
    });

    const snapshot = service.snapshot();

    expect(snapshot.chat).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ status: 'started', count: 1 }),
        expect.objectContaining({ status: 'completed', count: 1 }),
      ]),
    );
    expect(snapshot.upstream[0]).toMatchObject({
      service: 'python',
      operation: 'POST /api/chat/agentic',
      count: 2,
      errorCount: 1,
      timeoutCount: 1,
      avgDurationMs: 15125,
    });
  });
});
