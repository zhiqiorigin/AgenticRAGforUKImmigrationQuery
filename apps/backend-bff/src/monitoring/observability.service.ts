import {
  Injectable,
  Logger,
  OnModuleDestroy,
  OnModuleInit,
  Optional,
} from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { randomUUID } from 'crypto';
import { Repository } from 'typeorm';
import type { CurrentUser } from '../auth/types/current-user.type';
import { ProductTelemetryBatchDto } from './dto/product-telemetry.dto';
import {
  AgentRunRecord,
  LlmUsageRecord,
  ProductEventRecord,
} from './entities/observability.entity';
import {
  AgentTerminalStatus,
  sanitizeTelemetryDimensions,
} from './observability.contracts';
import { TrafficMonitoringService } from './traffic-monitoring.service';

type UsageCall = {
  callId: string;
  provider: string;
  model: string;
  operation: string;
  inputTokens: number;
  outputTokens: number;
  totalTokens: number;
  cachedInputTokens?: number;
  reasoningTokens?: number;
  durationMs?: number;
  status?: string;
  retryIndex?: number;
};

const MODEL_PRICE_CATALOG = {
  version: 'model-prices.v1',
  effectiveFrom: '2026-08-02T00:00:00.000Z',
  pricesMicrosPerMillionTokens: {
    'gpt-4o-mini': { input: 150_000, output: 600_000 },
    default: { input: 2_500_000, output: 10_000_000 },
  },
} as const;

export type AgentUsageSummary = {
  handler?: string;
  route?: string;
  durationMs?: number;
  verified?: boolean;
  calls?: UsageCall[];
};

@Injectable()
export class ObservabilityService implements OnModuleInit, OnModuleDestroy {
  private readonly logger = new Logger(ObservabilityService.name);
  private maintenanceTimer?: NodeJS.Timeout;

  constructor(
    private readonly traffic: TrafficMonitoringService,
    @Optional()
    @InjectRepository(AgentRunRecord)
    private readonly runs?: Repository<AgentRunRecord>,
    @Optional()
    @InjectRepository(LlmUsageRecord)
    private readonly usage?: Repository<LlmUsageRecord>,
    @Optional()
    @InjectRepository(ProductEventRecord)
    private readonly events?: Repository<ProductEventRecord>,
  ) {}

  onModuleInit() {
    this.maintenanceTimer = setInterval(
      () => {
        void this.runRetention();
      },
      24 * 60 * 60 * 1000,
    );
    this.maintenanceTimer.unref();
  }

  onModuleDestroy() {
    if (this.maintenanceTimer) clearInterval(this.maintenanceTimer);
  }

  startRun(input: {
    runId: string;
    requestId?: string;
    userId?: string;
    conversationId?: string;
  }): void {
    if (!this.runs) return;
    const record = this.runs.create({
      runId: input.runId,
      requestId: input.requestId ?? null,
      userId: input.userId ?? null,
      conversationId: input.conversationId ?? null,
      status: 'started',
      handler: null,
      route: null,
      durationMs: null,
      inputTokens: '0',
      outputTokens: '0',
      totalTokens: '0',
      estimatedCostMicros: '0',
      usageVerified: false,
      errorCode: null,
      startedAt: new Date(),
      completedAt: null,
    });
    void this.runs
      .upsert(record, ['runId'])
      .catch((error) => this.failOpen('start run', error));
  }

  completeRun(input: {
    runId: string;
    status: AgentTerminalStatus;
    errorCode?: string;
    summary?: AgentUsageSummary;
  }): void {
    if (!this.runs) return;
    void this.persistRunCompletion(input).catch((error) =>
      this.failOpen('complete run', error),
    );
  }

  async ingest(
    batch: ProductTelemetryBatchDto,
    user?: CurrentUser,
  ): Promise<{ accepted: number; duplicates: number }> {
    if (!this.events || batch.events.length === 0)
      return { accepted: 0, duplicates: 0 };
    const records = batch.events.map((event) =>
      this.events!.create({
        eventId: event.eventId,
        schemaVersion: event.schemaVersion,
        name: event.name,
        userId: user?.id ?? null,
        sessionId: event.sessionId,
        requestId: event.requestId ?? null,
        runId: event.runId ?? null,
        dimensions: sanitizeTelemetryDimensions(event.dimensions),
        occurredAt: new Date(event.occurredAt),
      }),
    );
    const result = await this.events
      .createQueryBuilder()
      .insert()
      .values(records)
      .orIgnore()
      .execute();
    const accepted = result.identifiers.length;
    return { accepted, duplicates: records.length - accepted };
  }

  async overview(rangeHours = 24) {
    const boundedHours = Math.min(Math.max(rangeHours, 1), 24 * 30);
    const from = new Date(Date.now() - boundedHours * 3_600_000);
    const traffic = this.traffic.snapshot();
    const [runAggregate, lifecycle, requestAggregate] = await Promise.all([
      this.aggregateRuns(from),
      this.aggregateLifecycle(from),
      this.aggregateRequests(from),
    ]);
    const latestAt =
      [runAggregate.latestAt, requestAggregate.latestAt]
        .filter((value): value is string => Boolean(value))
        .sort()
        .at(-1) ?? null;
    const freshnessStatus = this.runs && this.events ? 'fresh' : 'partial';
    return {
      schemaVersion: 'operations-overview.v1',
      generatedAt: new Date().toISOString(),
      range: {
        from: from.toISOString(),
        to: new Date().toISOString(),
        hours: boundedHours,
        timezone: 'UTC',
      },
      freshness: { status: freshnessStatus, latestAt },
      requests: {
        total: requestAggregate.total,
        errors: requestAggregate.errors,
        errorRate: requestAggregate.total
          ? requestAggregate.errors / requestAggregate.total
          : 0,
        p95LatencyMs: requestAggregate.p95LatencyMs,
      },
      agents: {
        totalRuns: runAggregate.totalRuns,
        completed: runAggregate.completed,
        failed: Math.max(runAggregate.terminal - runAggregate.completed, 0),
        successRate: runAggregate.terminal
          ? runAggregate.completed / runAggregate.terminal
          : 0,
        p95LatencyMs: runAggregate.p95LatencyMs,
      },
      usage: {
        totalTokens: runAggregate.totalTokens,
        estimatedCostMicros: runAggregate.estimatedCostMicros,
        currency: 'USD',
        verifiedRuns: runAggregate.verifiedRuns,
      },
      lifecycle,
      upstream: traffic.upstream,
    };
  }

  async listRuns(rangeHours = 24, limit = 50, cursor?: string) {
    if (!this.runs) return { items: [], nextCursor: null };
    const from = new Date(
      Date.now() - Math.min(Math.max(rangeHours, 1), 720) * 3_600_000,
    );
    const boundedLimit = Math.min(Math.max(limit, 1), 100);
    const query = this.runs
      .createQueryBuilder('run')
      .where('run.started_at >= :from', { from })
      .orderBy('run.started_at', 'DESC')
      .take(boundedLimit + 1);
    if (cursor && !Number.isNaN(Date.parse(cursor)))
      query.andWhere('run.started_at < :cursor', { cursor: new Date(cursor) });
    const records = await query.getMany();
    const hasMore = records.length > boundedLimit;
    const items = records.slice(0, boundedLimit);
    return {
      items: items.map((item) => this.sanitizeRun(item)),
      nextCursor: hasMore
        ? (items.at(-1)?.startedAt.toISOString() ?? null)
        : null,
    };
  }

  async runDetail(runId: string) {
    if (!this.runs || !this.usage) return null;
    const run = await this.runs.findOne({ where: { runId } });
    if (!run) return null;
    const calls = await this.usage.find({
      where: { runId },
      order: { createdAt: 'ASC' },
    });
    return {
      ...this.sanitizeRun(run),
      calls: calls.map(({ id: _id, ...call }) => call),
    };
  }

  async productFunnel(rangeHours = 24) {
    if (!this.events)
      return {
        generatedAt: new Date().toISOString(),
        rangeHours,
        sessions: 0,
        events: [],
      };
    const from = new Date(
      Date.now() - Math.min(Math.max(rangeHours, 1), 720) * 3_600_000,
    );
    const productNames = [
      'chat.message.sent',
      'conversation.created',
      'conversation.selected',
      'application.saved',
      'application.step.completed',
      'application.proposal.reviewed',
      'attachment.added',
      'citation.opened',
    ];
    const [rows, sessionRow] = await Promise.all([
      this.events
        .createQueryBuilder('event')
        .select('event.name', 'name')
        .addSelect('COUNT(*)', 'count')
        .where('event.occurred_at >= :from', { from })
        .andWhere('event.name IN (:...productNames)', { productNames })
        .groupBy('event.name')
        .orderBy('COUNT(*)', 'DESC')
        .getRawMany<{ name: string; count: string }>(),
      this.events
        .createQueryBuilder('event')
        .select('COUNT(DISTINCT event.session_id)', 'sessions')
        .where('event.occurred_at >= :from', { from })
        .andWhere('event.name IN (:...productNames)', { productNames })
        .getRawOne<{ sessions: string }>(),
    ]);
    return {
      generatedAt: new Date().toISOString(),
      rangeHours,
      sessions: Number(sessionRow?.sessions ?? 0),
      events: rows.map((row) => ({ name: row.name, count: Number(row.count) })),
    };
  }

  async tokenUsage(rangeHours = 24) {
    if (!this.runs)
      return {
        generatedAt: new Date().toISOString(),
        priceCatalogVersion: MODEL_PRICE_CATALOG.version,
        items: [],
      };
    const from = this.rangeStart(rangeHours);
    const rows = await this.runs
      .createQueryBuilder('run')
      .select("COALESCE(run.handler, run.route, 'unknown')", 'handler')
      .addSelect('COUNT(*)', 'runs')
      .addSelect('COALESCE(SUM(run.total_tokens::numeric), 0)', 'totalTokens')
      .addSelect(
        'COALESCE(SUM(run.estimated_cost_micros::numeric), 0)',
        'estimatedCostMicros',
      )
      .where('run.started_at >= :from', { from })
      .groupBy("COALESCE(run.handler, run.route, 'unknown')")
      .orderBy('COALESCE(SUM(run.total_tokens::numeric), 0)', 'DESC')
      .getRawMany<{
        handler: string;
        runs: string;
        totalTokens: string;
        estimatedCostMicros: string;
      }>();
    return {
      generatedAt: new Date().toISOString(),
      priceCatalogVersion: MODEL_PRICE_CATALOG.version,
      items: rows.map((row) => ({
        handler: row.handler,
        runs: Number(row.runs),
        totalTokens: Number(row.totalTokens),
        estimatedCostMicros: Number(row.estimatedCostMicros),
      })),
    };
  }

  async errors(rangeHours = 24) {
    const from = this.rangeStart(rangeHours);
    const [agentRows, telemetryRows] = await Promise.all([
      this.aggregateAgentErrors(from),
      this.aggregateTelemetryErrors(from),
    ]);
    return {
      generatedAt: new Date().toISOString(),
      items: [...agentRows, ...telemetryRows].sort((a, b) => b.count - a.count),
    };
  }

  async timeseries(rangeHours = 24) {
    const boundedHours = Math.min(Math.max(rangeHours, 1), 720);
    const from = this.rangeStart(boundedHours);
    const interval = boundedHours <= 24 ? 'hour' : 'day';
    const intervalMs =
      interval === 'hour' ? 60 * 60 * 1000 : 24 * 60 * 60 * 1000;
    const buckets = new Map<
      string,
      {
        timestamp: string;
        runs: number;
        failed: number;
        tokens: number;
        agentP95LatencyMs: number;
        requests: number;
        requestErrors: number;
        requestDurationMs: number;
      }
    >();
    const createBucket = (timestamp: string) =>
      buckets.get(timestamp) ?? {
        timestamp,
        runs: 0,
        failed: 0,
        tokens: 0,
        agentP95LatencyMs: 0,
        requests: 0,
        requestErrors: 0,
        requestDurationMs: 0,
      };
    const firstBucket = Math.floor(from.getTime() / intervalMs) * intervalMs;
    const lastBucket = Math.floor(Date.now() / intervalMs) * intervalMs;
    for (
      let timestamp = firstBucket;
      timestamp <= lastBucket;
      timestamp += intervalMs
    ) {
      const key = new Date(timestamp).toISOString();
      buckets.set(key, createBucket(key));
    }
    const [runRows, requestRows] = await Promise.all([
      this.aggregateRunTimeseries(from, interval),
      this.aggregateRequestTimeseries(from, interval),
    ]);
    for (const run of runRows) {
      const timestamp = new Date(run.timestamp).toISOString();
      const bucket = createBucket(timestamp);
      bucket.runs = Number(run.runs);
      bucket.failed = Number(run.failed);
      bucket.tokens = Number(run.tokens);
      bucket.agentP95LatencyMs = Math.round(Number(run.agentP95LatencyMs || 0));
      buckets.set(timestamp, bucket);
    }
    for (const request of requestRows) {
      const timestamp = new Date(request.timestamp).toISOString();
      const bucket = createBucket(timestamp);
      bucket.requests = Number(request.requests);
      bucket.requestErrors = Number(request.requestErrors);
      bucket.requestDurationMs = Number(request.requestDurationMs || 0);
      buckets.set(timestamp, bucket);
    }
    return {
      generatedAt: new Date().toISOString(),
      interval,
      items: [...buckets.values()]
        .sort((a, b) => a.timestamp.localeCompare(b.timestamp))
        .map(({ requestDurationMs, ...bucket }) => ({
          ...bucket,
          avgLatencyMs: bucket.requests
            ? Math.round((requestDurationMs / bucket.requests) * 100) / 100
            : 0,
        })),
    };
  }

  async frontendTelemetry(rangeHours = 24) {
    const boundedHours = Math.min(Math.max(rangeHours, 1), 720);
    const from = this.rangeStart(boundedHours);
    const to = new Date();
    const interval = boundedHours <= 24 ? 'hour' : 'day';
    const intervalMs =
      interval === 'hour' ? 60 * 60 * 1000 : 24 * 60 * 60 * 1000;
    const empty = {
      schemaVersion: 'frontend-telemetry.v3',
      generatedAt: to.toISOString(),
      range: {
        from: from.toISOString(),
        to: to.toISOString(),
        hours: boundedHours,
        timezone: 'UTC',
      },
      totals: { events: 0, sessions: 0 },
      api: { completed: 0, failed: 0, successRate: 0, p95DurationMs: 0 },
      sse: {
        started: 0,
        completed: 0,
        failed: 0,
        cancelled: 0,
        completionRate: 0,
        p95DurationMs: 0,
      },
      actions: [],
      apiRoutes: [],
      webVitals: [],
      webVitalRoutes: [],
      timeseries: { interval, items: [] },
      recentEvents: [],
    };
    if (!this.events) return empty;

    const productNames = [
      'chat.message.sent',
      'conversation.created',
      'conversation.selected',
      'application.saved',
      'application.step.completed',
      'application.proposal.reviewed',
      'attachment.added',
      'citation.opened',
    ];
    const baseQuery = () =>
      this.events!.createQueryBuilder('event')
        .where('event.occurred_at >= :from', { from })
        .andWhere(
          "COALESCE(event.dimensions->>'route', '') NOT LIKE :operationsApiRoute",
          { operationsApiRoute: '/bff/operations/%' },
        )
        .andWhere(
          "COALESCE(event.dimensions->>'route', '') NOT LIKE :operationsPageRoute",
          { operationsPageRoute: '/workspace/operations%' },
        );

    const [
      summaryRow,
      actionRows,
      apiRouteRows,
      vitalRows,
      vitalRouteRows,
      trendRows,
      recentRows,
    ] = await Promise.all([
      baseQuery()
        .select('COUNT(*)', 'events')
        .addSelect('COUNT(DISTINCT event.session_id)', 'sessions')
        .addSelect(
          "COUNT(*) FILTER (WHERE event.name = 'api.request.completed')",
          'apiCompleted',
        )
        .addSelect(
          "COUNT(*) FILTER (WHERE event.name = 'api.request.failed')",
          'apiFailed',
        )
        .addSelect(
          "COUNT(*) FILTER (WHERE event.name = 'sse.started')",
          'sseStarted',
        )
        .addSelect(
          "COUNT(*) FILTER (WHERE event.name = 'sse.completed')",
          'sseCompleted',
        )
        .addSelect(
          "COUNT(*) FILTER (WHERE event.name = 'sse.failed')",
          'sseFailed',
        )
        .addSelect(
          "COUNT(*) FILTER (WHERE event.name = 'sse.cancelled')",
          'sseCancelled',
        )
        .addSelect(
          "COALESCE(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY COALESCE(NULLIF(event.dimensions->>'durationMs', '')::double precision, NULLIF(event.dimensions->>'rating', '')::double precision)) FILTER (WHERE event.name = 'api.request.completed'), 0)",
          'apiP95DurationMs',
        )
        .addSelect(
          "COALESCE(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY COALESCE(NULLIF(event.dimensions->>'durationMs', '')::double precision, NULLIF(event.dimensions->>'rating', '')::double precision)) FILTER (WHERE event.name = 'sse.completed'), 0)",
          'sseP95DurationMs',
        )
        .getRawOne<Record<string, string>>(),
      baseQuery()
        .select('event.name', 'name')
        .addSelect('COUNT(*)', 'count')
        .andWhere('event.name IN (:...productNames)', { productNames })
        .groupBy('event.name')
        .orderBy('COUNT(*)', 'DESC')
        .getRawMany<{ name: string; count: string }>(),
      this.requestEventsQuery(from)
        .select(
          "COALESCE(NULLIF(event.dimensions->>'route', ''), 'unknown')",
          'route',
        )
        .addSelect(
          "COALESCE(NULLIF(event.dimensions->>'method', ''), 'UNKNOWN')",
          'method',
        )
        .addSelect('COUNT(*)', 'total')
        .addSelect(
          "COUNT(*) FILTER (WHERE event.name = 'api.request.completed')",
          'completed',
        )
        .addSelect(
          "COUNT(*) FILTER (WHERE event.name = 'api.request.failed')",
          'failed',
        )
        .addSelect(
          "COALESCE(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY COALESCE(NULLIF(event.dimensions->>'durationMs', '')::double precision, NULLIF(event.dimensions->>'rating', '')::double precision)) FILTER (WHERE event.name = 'api.request.completed'), 0)",
          'p95DurationMs',
        )
        .groupBy("COALESCE(NULLIF(event.dimensions->>'route', ''), 'unknown')")
        .addGroupBy(
          "COALESCE(NULLIF(event.dimensions->>'method', ''), 'UNKNOWN')",
        )
        .orderBy('COUNT(*)', 'DESC')
        .addOrderBy(
          "COALESCE(NULLIF(event.dimensions->>'route', ''), 'unknown')",
          'ASC',
        )
        .limit(50)
        .getRawMany<{
          route: string;
          method: string;
          total: string;
          completed: string;
          failed: string;
          p95DurationMs: string;
        }>(),
      baseQuery()
        .select(
          "COALESCE(event.dimensions->>'metricName', 'unknown')",
          'metricName',
        )
        .addSelect(
          "COALESCE(event.dimensions->>'unit', CASE WHEN event.dimensions->>'metricName' = 'CLS' THEN 'score' ELSE 'ms' END)",
          'unit',
        )
        .addSelect('COUNT(*)', 'count')
        .addSelect(
          "COALESCE(PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY COALESCE(NULLIF(event.dimensions->>'durationMs', '')::double precision, NULLIF(event.dimensions->>'score', '')::double precision, NULLIF(event.dimensions->>'rating', '')::double precision)), 0)",
          'p75Value',
        )
        .andWhere("event.name = 'web_vital'")
        .andWhere("COALESCE(event.dimensions->>'metricName', '') NOT IN ('LCP', 'FCP', 'TTFB') OR COALESCE(NULLIF(event.dimensions->>'durationMs', '')::double precision, 0) <= 15000")
        .groupBy("COALESCE(event.dimensions->>'metricName', 'unknown')")
        .addGroupBy(
          "COALESCE(event.dimensions->>'unit', CASE WHEN event.dimensions->>'metricName' = 'CLS' THEN 'score' ELSE 'ms' END)",
        )
        .orderBy('COUNT(*)', 'DESC')
        .getRawMany<{
          metricName: string;
          unit: 'ms' | 'score';
          count: string;
          p75Value: string;
        }>(),
      baseQuery()
        .select(
          "COALESCE(NULLIF(event.dimensions->>'route', ''), 'unknown')",
          'route',
        )
        .addSelect(
          "COALESCE(event.dimensions->>'metricName', 'unknown')",
          'metricName',
        )
        .addSelect(
          "COALESCE(event.dimensions->>'unit', CASE WHEN event.dimensions->>'metricName' = 'CLS' THEN 'score' ELSE 'ms' END)",
          'unit',
        )
        .addSelect('COUNT(*)', 'count')
        .addSelect(
          "COALESCE(PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY COALESCE(NULLIF(event.dimensions->>'durationMs', '')::double precision, NULLIF(event.dimensions->>'score', '')::double precision, NULLIF(event.dimensions->>'rating', '')::double precision)), 0)",
          'p75Value',
        )
        .andWhere("event.name = 'web_vital'")
        .andWhere("COALESCE(event.dimensions->>'metricName', '') NOT IN ('LCP', 'FCP', 'TTFB') OR COALESCE(NULLIF(event.dimensions->>'durationMs', '')::double precision, 0) <= 15000")
        .groupBy("COALESCE(NULLIF(event.dimensions->>'route', ''), 'unknown')")
        .addGroupBy("COALESCE(event.dimensions->>'metricName', 'unknown')")
        .addGroupBy(
          "COALESCE(event.dimensions->>'unit', CASE WHEN event.dimensions->>'metricName' = 'CLS' THEN 'score' ELSE 'ms' END)",
        )
        .orderBy(
          "COALESCE(NULLIF(event.dimensions->>'route', ''), 'unknown')",
          'ASC',
        )
        .addOrderBy(
          "COALESCE(event.dimensions->>'metricName', 'unknown')",
          'ASC',
        )
        .getRawMany<{
          route: string;
          metricName: string;
          unit: 'ms' | 'score';
          count: string;
          p75Value: string;
        }>(),
      baseQuery()
        .select(`DATE_TRUNC('${interval}', event.occurred_at)`, 'timestamp')
        .addSelect('COUNT(*)', 'events')
        .addSelect(
          "COUNT(*) FILTER (WHERE event.name = 'api.request.completed')",
          'apiCompleted',
        )
        .addSelect(
          "COUNT(*) FILTER (WHERE event.name = 'api.request.failed')",
          'apiFailed',
        )
        .addSelect(
          "COUNT(*) FILTER (WHERE event.name = 'sse.completed')",
          'sseCompleted',
        )
        .addSelect(
          "COUNT(*) FILTER (WHERE event.name = 'sse.failed')",
          'sseFailed',
        )
        .addSelect(
          "COUNT(*) FILTER (WHERE event.name = 'sse.cancelled')",
          'sseCancelled',
        )
        .addSelect(
          'COUNT(*) FILTER (WHERE event.name IN (:...productNames))',
          'userActions',
        )
        .setParameter('productNames', productNames)
        .groupBy('timestamp')
        .orderBy('timestamp', 'ASC')
        .getRawMany<{
          timestamp: string;
          events: string;
          apiCompleted: string;
          apiFailed: string;
          sseCompleted: string;
          sseFailed: string;
          sseCancelled: string;
          userActions: string;
        }>(),
      baseQuery()
        .select([
          'event.eventId',
          'event.name',
          'event.occurredAt',
          'event.sessionId',
          'event.requestId',
          'event.runId',
          'event.dimensions',
        ])
        .andWhere(
          "(event.name IN ('api.request.failed', 'sse.failed', 'route.error') OR (event.name = 'application.saved' AND event.dimensions->>'status' = 'failed'))",
        )
        .orderBy('event.occurred_at', 'DESC')
        .take(50)
        .getMany(),
    ]);

    const summary = summaryRow ?? {};
    const apiCompleted = Number(summary.apiCompleted ?? 0);
    const apiFailed = Number(summary.apiFailed ?? 0);
    const apiTerminal = apiCompleted + apiFailed;
    const sseCompleted = Number(summary.sseCompleted ?? 0);
    const sseFailed = Number(summary.sseFailed ?? 0);
    const sseCancelled = Number(summary.sseCancelled ?? 0);
    const sseTerminal = sseCompleted + sseFailed + sseCancelled;
    const buckets = new Map<
      string,
      {
        timestamp: string;
        events: number;
        apiCompleted: number;
        apiFailed: number;
        sseCompleted: number;
        sseFailed: number;
        sseCancelled: number;
        userActions: number;
      }
    >();
    const firstBucket = Math.floor(from.getTime() / intervalMs) * intervalMs;
    const lastBucket = Math.floor(to.getTime() / intervalMs) * intervalMs;
    for (
      let timestamp = firstBucket;
      timestamp <= lastBucket;
      timestamp += intervalMs
    ) {
      const key = new Date(timestamp).toISOString();
      buckets.set(key, {
        timestamp: key,
        events: 0,
        apiCompleted: 0,
        apiFailed: 0,
        sseCompleted: 0,
        sseFailed: 0,
        sseCancelled: 0,
        userActions: 0,
      });
    }
    for (const row of trendRows) {
      const timestamp = new Date(row.timestamp).toISOString();
      buckets.set(timestamp, {
        timestamp,
        events: Number(row.events),
        apiCompleted: Number(row.apiCompleted),
        apiFailed: Number(row.apiFailed),
        sseCompleted: Number(row.sseCompleted),
        sseFailed: Number(row.sseFailed),
        sseCancelled: Number(row.sseCancelled),
        userActions: Number(row.userActions),
      });
    }

    return {
      ...empty,
      totals: {
        events: Number(summary.events ?? 0),
        sessions: Number(summary.sessions ?? 0),
      },
      api: {
        completed: apiCompleted,
        failed: apiFailed,
        successRate: apiTerminal ? apiCompleted / apiTerminal : 0,
        p95DurationMs: Math.round(Number(summary.apiP95DurationMs ?? 0)),
      },
      sse: {
        started: Number(summary.sseStarted ?? 0),
        completed: sseCompleted,
        failed: sseFailed,
        cancelled: sseCancelled,
        completionRate: sseTerminal ? sseCompleted / sseTerminal : 0,
        p95DurationMs: Math.round(Number(summary.sseP95DurationMs ?? 0)),
      },
      actions: actionRows.map((row) => ({
        name: row.name,
        count: Number(row.count),
      })),
      apiRoutes: apiRouteRows.map((row) => {
        const completed = Number(row.completed);
        const failed = Number(row.failed);
        const total = Number(row.total);
        return {
          route: row.route,
          method: row.method,
          total,
          completed,
          failed,
          successRate: total ? completed / total : 0,
          p95DurationMs: Math.round(Number(row.p95DurationMs)),
        };
      }),
      webVitals: vitalRows.map((row) => ({
        metricName: row.metricName,
        unit: row.unit,
        count: Number(row.count),
        p75Value:
          row.unit === 'score'
            ? Math.round(Number(row.p75Value) * 1000) / 1000
            : Math.round(Number(row.p75Value)),
      })),
      webVitalRoutes: vitalRouteRows.map((row) => ({
        route: row.route,
        metricName: row.metricName,
        unit: row.unit,
        count: Number(row.count),
        p75Value:
          row.unit === 'score'
            ? Math.round(Number(row.p75Value) * 1000) / 1000
            : Math.round(Number(row.p75Value)),
      })),
      timeseries: {
        interval,
        items: [...buckets.values()].sort((a, b) =>
          a.timestamp.localeCompare(b.timestamp),
        ),
      },
      recentEvents: recentRows.map((event) => ({
        eventId: event.eventId,
        name: event.name,
        occurredAt: event.occurredAt.toISOString(),
        sessionId: event.sessionId,
        requestId: event.requestId,
        runId: event.runId,
        dimensions: event.dimensions,
      })),
    };
  }

  private rangeStart(rangeHours: number): Date {
    return new Date(
      Date.now() - Math.min(Math.max(rangeHours, 1), 720) * 3_600_000,
    );
  }

  private async aggregateRuns(from: Date) {
    if (!this.runs)
      return {
        totalRuns: 0,
        completed: 0,
        terminal: 0,
        totalTokens: 0,
        estimatedCostMicros: 0,
        verifiedRuns: 0,
        p95LatencyMs: 0,
        latestAt: null as string | null,
      };
    const row = await this.runs
      .createQueryBuilder('run')
      .select('COUNT(*)', 'totalRuns')
      .addSelect(
        "COUNT(*) FILTER (WHERE run.status = 'completed')",
        'completed',
      )
      .addSelect("COUNT(*) FILTER (WHERE run.status <> 'started')", 'terminal')
      .addSelect('COALESCE(SUM(run.total_tokens::numeric), 0)', 'totalTokens')
      .addSelect(
        'COALESCE(SUM(run.estimated_cost_micros::numeric), 0)',
        'estimatedCostMicros',
      )
      .addSelect(
        'COUNT(*) FILTER (WHERE run.usage_verified = true)',
        'verifiedRuns',
      )
      .addSelect(
        'COALESCE(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY run.duration_ms) FILTER (WHERE run.duration_ms IS NOT NULL), 0)',
        'p95LatencyMs',
      )
      .addSelect('MAX(run.updated_at)', 'latestAt')
      .where('run.started_at >= :from', { from })
      .getRawOne<Record<string, string | null>>();
    return {
      totalRuns: Number(row?.totalRuns ?? 0),
      completed: Number(row?.completed ?? 0),
      terminal: Number(row?.terminal ?? 0),
      totalTokens: Number(row?.totalTokens ?? 0),
      estimatedCostMicros: Number(row?.estimatedCostMicros ?? 0),
      verifiedRuns: Number(row?.verifiedRuns ?? 0),
      p95LatencyMs: Math.round(Number(row?.p95LatencyMs ?? 0)),
      latestAt: row?.latestAt ?? null,
    };
  }

  private async aggregateLifecycle(from: Date) {
    if (!this.runs) return [];
    const rows = await this.runs
      .createQueryBuilder('run')
      .select('run.status', 'status')
      .addSelect('COUNT(*)', 'count')
      .addSelect('MAX(run.updated_at)', 'lastSeenAt')
      .where('run.started_at >= :from', { from })
      .groupBy('run.status')
      .orderBy('run.status', 'ASC')
      .getRawMany<{ status: string; count: string; lastSeenAt: string }>();
    return rows.map((row) => ({
      status: row.status,
      count: Number(row.count),
      lastSeenAt: row.lastSeenAt,
    }));
  }

  private requestEventsQuery(from: Date) {
    return this.events!.createQueryBuilder('event')
      .where('event.occurred_at >= :from', { from })
      .andWhere('event.name IN (:...requestNames)', {
        requestNames: ['api.request.completed', 'api.request.failed'],
      })
      .andWhere(
        "COALESCE(event.dimensions->>'route', '') NOT LIKE :operationsRoute",
        { operationsRoute: '/bff/operations/%' },
      );
  }

  private async aggregateRequests(from: Date) {
    if (!this.events)
      return {
        total: 0,
        errors: 0,
        p95LatencyMs: 0,
        latestAt: null as string | null,
      };
    const row = await this.requestEventsQuery(from)
      .select('COUNT(*)', 'total')
      .addSelect(
        "COUNT(*) FILTER (WHERE event.name = 'api.request.failed')",
        'errors',
      )
      .addSelect(
        "COALESCE(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY COALESCE(NULLIF(event.dimensions->>'durationMs', '')::double precision, NULLIF(event.dimensions->>'rating', '')::double precision)) FILTER (WHERE event.name = 'api.request.completed'), 0)",
        'p95LatencyMs',
      )
      .addSelect('MAX(event.received_at)', 'latestAt')
      .getRawOne<Record<string, string | null>>();
    return {
      total: Number(row?.total ?? 0),
      errors: Number(row?.errors ?? 0),
      p95LatencyMs: Math.round(Number(row?.p95LatencyMs ?? 0)),
      latestAt: row?.latestAt ?? null,
    };
  }

  private async aggregateRunTimeseries(from: Date, interval: 'hour' | 'day') {
    if (!this.runs) return [];
    return this.runs
      .createQueryBuilder('run')
      .select(`DATE_TRUNC('${interval}', run.started_at)`, 'timestamp')
      .addSelect('COUNT(*)', 'runs')
      .addSelect(
        "COUNT(*) FILTER (WHERE run.status NOT IN ('started', 'completed'))",
        'failed',
      )
      .addSelect('COALESCE(SUM(run.total_tokens::numeric), 0)', 'tokens')
      .addSelect(
        'COALESCE(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY run.duration_ms) FILTER (WHERE run.duration_ms IS NOT NULL), 0)',
        'agentP95LatencyMs',
      )
      .where('run.started_at >= :from', { from })
      .groupBy('timestamp')
      .orderBy('timestamp', 'ASC')
      .getRawMany<{
        timestamp: string;
        runs: string;
        failed: string;
        tokens: string;
        agentP95LatencyMs: string;
      }>();
  }

  private async aggregateRequestTimeseries(
    from: Date,
    interval: 'hour' | 'day',
  ) {
    if (!this.events) return [];
    return this.requestEventsQuery(from)
      .select(`DATE_TRUNC('${interval}', event.occurred_at)`, 'timestamp')
      .addSelect('COUNT(*)', 'requests')
      .addSelect(
        "COUNT(*) FILTER (WHERE event.name = 'api.request.failed')",
        'requestErrors',
      )
      .addSelect(
        "COALESCE(SUM(COALESCE(NULLIF(event.dimensions->>'durationMs', '')::double precision, NULLIF(event.dimensions->>'rating', '')::double precision)) FILTER (WHERE event.name = 'api.request.completed'), 0)",
        'requestDurationMs',
      )
      .groupBy('timestamp')
      .orderBy('timestamp', 'ASC')
      .getRawMany<{
        timestamp: string;
        requests: string;
        requestErrors: string;
        requestDurationMs: string;
      }>();
  }

  private async aggregateAgentErrors(from: Date) {
    if (!this.runs) return [];
    const rows = await this.runs
      .createQueryBuilder('run')
      .select('COALESCE(run.error_code, run.status)', 'code')
      .addSelect("COALESCE(run.handler, run.route, 'agent')", 'operation')
      .addSelect('COUNT(*)', 'count')
      .addSelect('MIN(run.started_at)', 'firstAt')
      .addSelect('MAX(run.started_at)', 'lastAt')
      .where('run.started_at >= :from', { from })
      .andWhere("run.status NOT IN ('started', 'completed')")
      .groupBy('COALESCE(run.error_code, run.status)')
      .addGroupBy("COALESCE(run.handler, run.route, 'agent')")
      .getRawMany<{
        code: string;
        operation: string;
        count: string;
        firstAt: string;
        lastAt: string;
      }>();
    return rows.map((row) => ({
      ...row,
      source: 'agent',
      count: Number(row.count),
    }));
  }

  private async aggregateTelemetryErrors(from: Date) {
    if (!this.events) return [];
    const rows = await this.events
      .createQueryBuilder('event')
      .select("COALESCE(event.dimensions->>'errorType', event.name)", 'code')
      .addSelect(
        "COALESCE(event.dimensions->>'operation', event.dimensions->>'route', event.name)",
        'operation',
      )
      .addSelect('COUNT(*)', 'count')
      .addSelect('MIN(event.occurred_at)', 'firstAt')
      .addSelect('MAX(event.occurred_at)', 'lastAt')
      .where('event.occurred_at >= :from', { from })
      .andWhere(
        "(event.name IN ('api.request.failed', 'sse.failed', 'route.error') OR (event.name = 'application.saved' AND event.dimensions->>'status' = 'failed'))",
      )
      .andWhere(
        "COALESCE(event.dimensions->>'route', '') NOT LIKE :operationsRoute",
        { operationsRoute: '/bff/operations/%' },
      )
      .groupBy("COALESCE(event.dimensions->>'errorType', event.name)")
      .addGroupBy(
        "COALESCE(event.dimensions->>'operation', event.dimensions->>'route', event.name)",
      )
      .getRawMany<{
        code: string;
        operation: string;
        count: string;
        firstAt: string;
        lastAt: string;
      }>();
    return rows.map((row) => ({
      ...row,
      source: 'telemetry',
      count: Number(row.count),
    }));
  }

  private async persistRunCompletion(input: {
    runId: string;
    status: AgentTerminalStatus;
    errorCode?: string;
    summary?: AgentUsageSummary;
  }) {
    const existing = await this.runs!.findOne({
      where: { runId: input.runId },
    });
    const calls = input.summary?.calls ?? [];
    let inputTokens = 0,
      outputTokens = 0,
      totalTokens = 0,
      estimatedCostMicros = 0;
    for (const call of calls) {
      inputTokens += call.inputTokens || 0;
      outputTokens += call.outputTokens || 0;
      totalTokens += call.totalTokens || call.inputTokens + call.outputTokens;
      const cost = this.estimateCostMicros(call);
      estimatedCostMicros += cost;
      if (this.usage) {
        await this.usage.upsert(
          this.usage.create({
            id: randomUUID(),
            runId: input.runId,
            callId: call.callId,
            provider: call.provider,
            model: call.model,
            operation: call.operation,
            inputTokens: String(call.inputTokens || 0),
            outputTokens: String(call.outputTokens || 0),
            totalTokens: String(call.totalTokens || 0),
            cachedInputTokens: String(call.cachedInputTokens || 0),
            reasoningTokens: String(call.reasoningTokens || 0),
            durationMs: Math.round(call.durationMs || 0),
            status: call.status ?? 'completed',
            retryIndex: call.retryIndex ?? 0,
            estimatedCostMicros: String(cost),
          }),
          ['runId', 'callId'],
        );
      }
    }
    await this.runs!.save(
      this.runs!.create({
        ...(existing ?? {
          runId: input.runId,
          startedAt: new Date(),
          requestId: null,
          userId: null,
          conversationId: null,
        }),
        status: input.status,
        handler: input.summary?.handler ?? existing?.handler ?? null,
        route: input.summary?.route ?? existing?.route ?? null,
        durationMs: input.summary?.durationMs
          ? Math.round(input.summary.durationMs)
          : (existing?.durationMs ?? null),
        inputTokens: String(inputTokens),
        outputTokens: String(outputTokens),
        totalTokens: String(totalTokens),
        estimatedCostMicros: String(estimatedCostMicros),
        usageVerified: Boolean(input.summary?.verified && calls.length),
        errorCode: input.errorCode ?? null,
        completedAt: new Date(),
      }),
    );
  }

  private estimateCostMicros(call: UsageCall): number {
    if (call.provider !== 'openai') return 0;
    const model = call.model.toLowerCase();
    const price = model.includes('gpt-4o-mini')
      ? MODEL_PRICE_CATALOG.pricesMicrosPerMillionTokens['gpt-4o-mini']
      : MODEL_PRICE_CATALOG.pricesMicrosPerMillionTokens.default;
    return Math.round(
      ((call.inputTokens || 0) * price.input +
        (call.outputTokens || 0) * price.output) /
        1_000_000,
    );
  }

  private async runRetention() {
    if (!this.events) return;
    const days = Math.max(
      1,
      Number(process.env.TELEMETRY_PRODUCT_RETENTION_DAYS ?? 90),
    );
    const cutoff = new Date(Date.now() - days * 24 * 60 * 60 * 1000);
    try {
      await this.events
        .createQueryBuilder()
        .delete()
        .where('occurred_at < :cutoff', { cutoff })
        .execute();
    } catch (error) {
      this.failOpen('retention', error);
    }
  }

  private sanitizeRun(run: AgentRunRecord) {
    return {
      runId: run.runId,
      requestId: run.requestId,
      status: run.status,
      handler: run.handler,
      route: run.route,
      durationMs: run.durationMs,
      inputTokens: Number(run.inputTokens),
      outputTokens: Number(run.outputTokens),
      totalTokens: Number(run.totalTokens),
      estimatedCostMicros: Number(run.estimatedCostMicros),
      usageVerified: run.usageVerified,
      errorCode: run.errorCode,
      startedAt: run.startedAt.toISOString(),
      completedAt: run.completedAt?.toISOString() ?? null,
    };
  }

  private failOpen(operation: string, error: unknown) {
    this.logger.warn(
      `Observability ${operation} failed: ${error instanceof Error ? error.message : String(error)}`,
    );
  }
}
