import { Injectable } from '@nestjs/common';

type RouteStats = {
  method: string;
  path: string;
  count: number;
  errorCount: number;
  totalDurationMs: number;
  maxDurationMs: number;
  lastStatusCode: number | null;
  lastSeenAt: string | null;
};

type RecentRequest = {
  method: string;
  path: string;
  statusCode: number;
  durationMs: number;
  ok: boolean;
  timestamp: string;
};

@Injectable()
export class TrafficMetricsService {
  private readonly startedAt = new Date();
  private readonly routeStats = new Map<string, RouteStats>();
  private readonly recentRequests: RecentRequest[] = [];
  private readonly recentLimit = 50;

  record(input: {
    method: string;
    path: string;
    statusCode: number;
    durationMs: number;
    ok: boolean;
  }): void {
    const key = `${input.method} ${input.path}`;
    const existing = this.routeStats.get(key) ?? {
      method: input.method,
      path: input.path,
      count: 0,
      errorCount: 0,
      totalDurationMs: 0,
      maxDurationMs: 0,
      lastStatusCode: null,
      lastSeenAt: null,
    };

    existing.count += 1;
    existing.errorCount += input.ok ? 0 : 1;
    existing.totalDurationMs += input.durationMs;
    existing.maxDurationMs = Math.max(existing.maxDurationMs, input.durationMs);
    existing.lastStatusCode = input.statusCode;
    existing.lastSeenAt = new Date().toISOString();
    this.routeStats.set(key, existing);

    this.recentRequests.unshift({
      ...input,
      timestamp: existing.lastSeenAt,
    });
    this.recentRequests.splice(this.recentLimit);
  }

  snapshot() {
    const routes = Array.from(this.routeStats.values())
      .map((stats) => ({
        ...stats,
        avgDurationMs:
          stats.count === 0
            ? 0
            : Math.round((stats.totalDurationMs / stats.count) * 100) / 100,
        errorRate:
          stats.count === 0
            ? 0
            : Math.round((stats.errorCount / stats.count) * 10000) / 10000,
      }))
      .sort((first, second) => second.count - first.count);

    const totalRequests = routes.reduce((sum, route) => sum + route.count, 0);
    const totalErrors = routes.reduce((sum, route) => sum + route.errorCount, 0);

    return {
      service: 'uk-visa-helper-bff',
      startedAt: this.startedAt.toISOString(),
      uptimeSeconds: Math.floor((Date.now() - this.startedAt.getTime()) / 1000),
      totalRequests,
      totalErrors,
      errorRate:
        totalRequests === 0
          ? 0
          : Math.round((totalErrors / totalRequests) * 10000) / 10000,
      routes,
      recentRequests: this.recentRequests,
    };
  }
}
