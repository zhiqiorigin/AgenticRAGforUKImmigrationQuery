import { Inject, Injectable, Optional } from '@nestjs/common';
import { CacheService } from '../common/cache';

export type ChatLifecycleStatus =
  | 'started'
  | 'completed'
  | 'cancelled'
  | 'client_disconnect'
  | 'timeout'
  | 'upstream_error'
  | 'failed';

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

type CircuitState = 'open' | 'close' | 'halfOpen' | 'reject';

type CircuitStats = {
  state: CircuitState;
  count: number;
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

type LifecycleStats = {
  status: ChatLifecycleStatus;
  count: number;
  lastSeenAt: string | null;
};

type UpstreamStats = {
  service: string;
  operation: string;
  count: number;
  errorCount: number;
  timeoutCount: number;
  cancelledCount: number;
  totalDurationMs: number;
  maxDurationMs: number;
  lastStatusCode: number | null;
  lastSeenAt: string | null;
};

@Injectable()
export class TrafficMonitoringService {
  constructor(
    @Optional()
    @Inject(CacheService)
    private readonly cache?: CacheService,
  ) {}

  private readonly startedAt = new Date();
  private readonly routeStats = new Map<string, RouteStats>();
  private readonly chatStats = new Map<ChatLifecycleStatus, LifecycleStats>();
  private readonly upstreamStats = new Map<string, UpstreamStats>();
  private readonly recentRequests: RecentRequest[] = [];
  private readonly recentLimit = 50;
  private readonly circuitStats = new Map<CircuitState, CircuitStats>();

  recordHttpRequest(input: {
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

  record(input: {
    method: string;
    path: string;
    statusCode: number;
    durationMs: number;
    ok: boolean;
  }): void {
    this.recordHttpRequest(input);
  }

  recordChatLifecycle(status: ChatLifecycleStatus): void {
    const existing = this.chatStats.get(status) ?? {
      status,
      count: 0,
      lastSeenAt: null,
    };
    existing.count += 1;
    existing.lastSeenAt = new Date().toISOString();
    this.chatStats.set(status, existing);
  }

  recordCircuitEvent(state: CircuitState): void {
    const existing = this.circuitStats.get(state) ?? {
      state,
      count: 0,
      lastSeenAt: null,
    };
    existing.count += 1;
    existing.lastSeenAt = new Date().toISOString();
    this.circuitStats.set(state, existing);
  }

  recordPythonUpstream(input: {
    operation: string;
    statusCode?: number | null;
    durationMs: number;
    outcome: 'completed' | 'timeout' | 'cancelled' | 'upstream_error';
  }): void {
    const key = `python ${input.operation}`;
    const existing = this.upstreamStats.get(key) ?? {
      service: 'python',
      operation: input.operation,
      count: 0,
      errorCount: 0,
      timeoutCount: 0,
      cancelledCount: 0,
      totalDurationMs: 0,
      maxDurationMs: 0,
      lastStatusCode: null,
      lastSeenAt: null,
    };

    existing.count += 1;
    existing.errorCount += input.outcome === 'completed' ? 0 : 1;
    existing.timeoutCount += input.outcome === 'timeout' ? 1 : 0;
    existing.cancelledCount += input.outcome === 'cancelled' ? 1 : 0;
    existing.totalDurationMs += input.durationMs;
    existing.maxDurationMs = Math.max(existing.maxDurationMs, input.durationMs);
    existing.lastStatusCode = input.statusCode ?? null;
    existing.lastSeenAt = new Date().toISOString();
    this.upstreamStats.set(key, existing);
  }

  snapshot() {
    const routes = Array.from(this.routeStats.values())
      .map((stats) => ({
        ...stats,
        avgDurationMs: this.average(stats.totalDurationMs, stats.count),
        errorRate: this.rate(stats.errorCount, stats.count),
      }))
      .sort((first, second) => second.count - first.count);

    const totalRequests = routes.reduce((sum, route) => sum + route.count, 0);
    const totalErrors = routes.reduce(
      (sum, route) => sum + route.errorCount,
      0,
    );

    return {
      service: 'uk-visa-helper-bff',
      startedAt: this.startedAt.toISOString(),
      uptimeSeconds: Math.floor((Date.now() - this.startedAt.getTime()) / 1000),
      totalRequests,
      totalErrors,
      errorRate: this.rate(totalErrors, totalRequests),
      routes,
      chat: Array.from(this.chatStats.values()).sort((a, b) =>
        a.status.localeCompare(b.status),
      ),
      upstream: Array.from(this.upstreamStats.values()).map((stats) => ({
        ...stats,
        avgDurationMs: this.average(stats.totalDurationMs, stats.count),
        errorRate: this.rate(stats.errorCount, stats.count),
      })),
      circuit: Array.from(this.circuitStats.values()).sort((a, b) =>
        a.state.localeCompare(b.state),
      ),
      cache: this.cache?.stats() ?? null,
      recentRequests: this.recentRequests,
      note: 'In-memory monitoring for Stage 03 development; not a production source of truth.',
    };
  }

  prometheus(): string {
    const snapshot = this.snapshot();
    const lines = [
      '# HELP ukvc_bff_http_requests_total Total BFF HTTP requests.',
      '# TYPE ukvc_bff_http_requests_total counter',
      `ukvc_bff_http_requests_total ${snapshot.totalRequests}`,
      '# HELP ukvc_bff_http_errors_total Total BFF HTTP errors.',
      '# TYPE ukvc_bff_http_errors_total counter',
      `ukvc_bff_http_errors_total ${snapshot.totalErrors}`,
    ];
    for (const status of snapshot.chat) {
      lines.push(
        `ukvc_agent_lifecycle_total{status="${status.status}"} ${status.count}`,
      );
    }
    if (snapshot.cache) {
      lines.push(
        `ukvc_cache_hits_total ${snapshot.cache.hits}`,
        `ukvc_cache_misses_total ${snapshot.cache.misses}`,
        `ukvc_cache_sets_total ${snapshot.cache.sets}`,
        `ukvc_cache_evictions_total ${snapshot.cache.evictions}`,
        `ukvc_cache_entries ${snapshot.cache.size}`,
      );
    }
    for (const circuit of snapshot.circuit) {
      lines.push(
        `ukvc_circuit_events_total{state="${circuit.state}"} ${circuit.count}`,
      );
    }
    for (const upstream of snapshot.upstream) {
      const operation = upstream.operation.replace(/[^a-zA-Z0-9_ /.-]/g, '_');
      lines.push(
        `ukvc_python_upstream_requests_total{operation="${operation}"} ${upstream.count}`,
      );
      lines.push(
        `ukvc_python_upstream_errors_total{operation="${operation}"} ${upstream.errorCount}`,
      );
    }
    return `${lines.join('\n')}\n`;
  }

  private average(total: number, count: number): number {
    return count === 0 ? 0 : Math.round((total / count) * 100) / 100;
  }

  private rate(count: number, total: number): number {
    return total === 0 ? 0 : Math.round((count / total) * 10000) / 10000;
  }
}
