import { TrafficMetricsService } from './traffic-metrics.service';

describe('TrafficMetricsService', () => {
  it('records route traffic, errors, latency, and recent requests', () => {
    const service = new TrafficMetricsService();

    service.record({
      method: 'POST',
      path: '/api/chat/agentic',
      statusCode: 200,
      durationMs: 100,
      ok: true,
    });
    service.record({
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
});
