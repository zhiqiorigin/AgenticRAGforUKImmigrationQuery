import {
  BadGatewayException,
  GatewayTimeoutException,
  Injectable,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import CircuitBreaker from 'opossum';
import { TrafficMonitoringService } from '../monitoring/traffic-monitoring.service';

type QueryValue = string | number | boolean | null | undefined;

export interface PythonRequestOptions {
  signal?: AbortSignal;
  timeoutMs?: number;
  requestId?: string;
  runId?: string;
  traceparent?: string;
  tracestate?: string;
}

@Injectable()
export class PythonBackendClient {
  private readonly baseUrl: string;
  private readonly defaultTimeoutMs: number;
  private readonly requestBreaker: CircuitBreaker;
  private readonly streamBreaker: CircuitBreaker;

  constructor(
    private readonly configService: ConfigService,
    private readonly monitoring: TrafficMonitoringService,
  ) {
    this.baseUrl = this.normalizeBaseUrl(
      this.configService.get<string>('PYTHON_BACKEND_URL') ??
        'http://localhost:8000',
    );
    this.defaultTimeoutMs = Number(
      this.configService.get<string>('PYTHON_BACKEND_TIMEOUT_MS') ?? 120000,
    );

    const cbEnabled = this.readBoolean(
      this.configService.get<string>('PYTHON_CB_ENABLED'),
      true,
    );
    const cbThreshold = Number(
      this.configService.get<string>('PYTHON_CB_FAILURE_THRESHOLD') ?? '5',
    );
    const cbResetTimeout = Number(
      this.configService.get<string>('PYTHON_CB_RESET_TIMEOUT_MS') ?? '30000',
    );

    const breakerOptions = {
      timeout: false, // We use our own AbortController-based timeout
      resetTimeout: cbResetTimeout,
      errorThresholdPercentage: Math.round((cbThreshold / 10) * 100),
      rollingCountTimeout: 10_000,
      rollingCountBuckets: 10,
      volumeThreshold: cbThreshold,
      enabled: cbEnabled,
      errorFilter: (err: unknown) => !this._isInfraFault(err),
    };

    this.requestBreaker = new CircuitBreaker(
      this._executeRequest.bind(this),
      breakerOptions,
    );
    this.streamBreaker = new CircuitBreaker(
      this._executeStreamConnect.bind(this),
      breakerOptions,
    );

    this.requestBreaker.on('open', () =>
      this.monitoring.recordCircuitEvent('open'),
    );
    this.requestBreaker.on('close', () =>
      this.monitoring.recordCircuitEvent('close'),
    );
    this.requestBreaker.on('halfOpen', () =>
      this.monitoring.recordCircuitEvent('halfOpen'),
    );
    this.requestBreaker.on('reject', () =>
      this.monitoring.recordCircuitEvent('reject'),
    );
    this.streamBreaker.on('open', () =>
      this.monitoring.recordCircuitEvent('open'),
    );
    this.streamBreaker.on('close', () =>
      this.monitoring.recordCircuitEvent('close'),
    );
    this.streamBreaker.on('halfOpen', () =>
      this.monitoring.recordCircuitEvent('halfOpen'),
    );
    this.streamBreaker.on('reject', () =>
      this.monitoring.recordCircuitEvent('reject'),
    );
  }

  get<T = unknown>(
    path: string,
    query?: Record<string, QueryValue>,
    options: PythonRequestOptions = {},
  ): Promise<T> {
    return this.request<T>('GET', path, { query, ...options });
  }

  post<T = unknown>(
    path: string,
    body?: unknown,
    options: PythonRequestOptions = {},
  ): Promise<T> {
    return this.request<T>('POST', path, { body, ...options });
  }

  delete<T = unknown>(
    path: string,
    options: PythonRequestOptions = {},
  ): Promise<T> {
    return this.request<T>('DELETE', path, options);
  }

  async upload<T = unknown>(
    path: string,
    file: Express.Multer.File,
    fields: Record<string, QueryValue> = {},
    options: PythonRequestOptions = {},
  ): Promise<T> {
    const formData = new FormData();
    const arrayBuffer = file.buffer.buffer.slice(
      file.buffer.byteOffset,
      file.buffer.byteOffset + file.buffer.byteLength,
    ) as ArrayBuffer;
    formData.append(
      'file',
      new Blob([arrayBuffer], {
        type: file.mimetype || 'application/octet-stream',
      }),
      file.originalname,
    );

    for (const [key, value] of Object.entries(fields)) {
      if (value !== undefined && value !== null) {
        formData.append(key, String(value));
      }
    }

    return this.request<T>('POST', path, { body: formData, ...options });
  }

  async *stream<T = unknown>(
    path: string,
    body?: unknown,
    options: PythonRequestOptions = {},
  ): AsyncGenerator<T> {
    const request = this.createRequestContext(options);
    const startedAt = Date.now();
    let statusCode: number | null = null;
    let outcome: 'completed' | 'timeout' | 'cancelled' | 'upstream_error' =
      'completed';

    try {
      const url = this.buildUrl(path);
      const headers: HeadersInit =
        body instanceof FormData
          ? this.correlationHeaders(options)
          : {
              'content-type': 'application/json',
              accept:
                'text/event-stream, application/x-ndjson, application/json',
              ...this.correlationHeaders(options),
            };
      const requestBody: BodyInit | undefined =
        body instanceof FormData
          ? body
          : body !== undefined
            ? JSON.stringify(body)
            : undefined;

      const response = await this.streamBreaker.fire(
        url.toString(),
        headers,
        requestBody,
        request.signal,
      );
      statusCode = response.status;

      if (!response.ok) {
        const payload = await this.parseResponse(response);
        outcome = 'upstream_error';
        throw new BadGatewayException({
          code: 'upstream_error',
          message: 'Python stream request failed',
          statusCode: response.status,
          upstream: payload,
        });
      }
      if (!response.body) {
        throw new BadGatewayException({
          code: 'upstream_error',
          message: 'Python stream response body is empty',
        });
      }

      yield* this.readEventStream<T>(response.body);
    } catch (error) {
      const exception = this.toHttpException(
        error,
        request.timeoutController,
        options,
      );
      outcome = this.toUpstreamOutcome(exception);
      throw exception;
    } finally {
      this.monitoring.recordPythonUpstream({
        operation: `POST ${path}`,
        statusCode,
        durationMs: Date.now() - startedAt,
        outcome,
      });
      request.dispose();
    }
  }

  /**
   * Returns the current circuit breaker status for health checks.
   */
  circuitStatus(): {
    requestBreaker: { opened: boolean; halfOpen: boolean; closed: boolean };
    streamBreaker: { opened: boolean; halfOpen: boolean; closed: boolean };
  } {
    return {
      requestBreaker: {
        opened: this.requestBreaker.opened,
        halfOpen: this.requestBreaker.halfOpen,
        closed: this.requestBreaker.closed,
      },
      streamBreaker: {
        opened: this.streamBreaker.opened,
        halfOpen: this.streamBreaker.halfOpen,
        closed: this.streamBreaker.closed,
      },
    };
  }

  // ── Circuit breaker wrapped methods ──────────────────────────────────────

  private async _executeRequest(
    method: string,
    url: string,
    headers: HeadersInit,
    body: BodyInit | undefined,
    signal: AbortSignal,
  ): Promise<{ statusCode: number; payload: unknown }> {
    const response = await fetch(url, { method, headers, body, signal });
    const payload = await this.parseResponse(response);
    return { statusCode: response.status, payload };
  }

  private async _executeStreamConnect(
    url: string,
    headers: HeadersInit,
    body: BodyInit | undefined,
    signal: AbortSignal,
  ): Promise<Response> {
    return fetch(url, {
      method: 'POST',
      headers,
      body,
      signal,
    });
  }

  /** Only infrastructure faults (5xx, timeouts, network errors) count toward opening. */
  private _isInfraFault(err: unknown): boolean {
    if (err instanceof BadGatewayException) {
      const resp = err.getResponse();
      if (typeof resp === 'object' && resp !== null && 'statusCode' in resp) {
        const code = (resp as { statusCode: number }).statusCode;
        // 5xx = infra fault, 4xx = client error (not infra)
        return code >= 500;
      }
      // BadGatewayException with no statusCode → network-level failure
      return true;
    }
    if (err instanceof GatewayTimeoutException) {
      return true;
    }
    // Unknown errors are not considered infra faults (conservative)
    return false;
  }

  // ── Request execution ────────────────────────────────────────────────────

  private async request<T>(
    method: string,
    path: string,
    options: PythonRequestOptions & {
      body?: unknown;
      query?: Record<string, QueryValue>;
    } = {},
  ): Promise<T> {
    const request = this.createRequestContext(options);
    const url = this.buildUrl(path, options.query);
    const startedAt = Date.now();
    let statusCode: number | null = null;
    let outcome: 'completed' | 'timeout' | 'cancelled' | 'upstream_error' =
      'completed';

    try {
      const headers: HeadersInit = this.correlationHeaders(options);
      let body: BodyInit | undefined;

      if (options.body instanceof FormData) {
        body = options.body;
      } else if (options.body !== undefined) {
        headers['content-type'] = 'application/json';
        body = JSON.stringify(options.body);
      }

      const breaker = this.requestBreaker;

      if (!breaker.enabled) {
        // Circuit breaker disabled — call directly
        const response = await fetch(url, {
          method,
          headers,
          body,
          signal: request.signal,
        });
        statusCode = response.status;
        const payload = await this.parseResponse(response);

        if (!response.ok) {
          outcome = 'upstream_error';
          throw new BadGatewayException({
            code: 'upstream_error',
            message: 'Python backend request failed',
            statusCode: response.status,
            upstream: payload,
          });
        }

        return payload as T;
      }

      // Circuit breaker path
      try {
        const result = await breaker.fire(
          method,
          url,
          headers,
          body,
          request.signal,
        );
        statusCode = result.statusCode;
        const payload = result.payload;

        if (statusCode !== null && statusCode >= 400) {
          outcome = 'upstream_error';
          throw new BadGatewayException({
            code: 'upstream_error',
            message: 'Python backend request failed',
            statusCode,
            upstream: payload,
          });
        }

        return payload as T;
      } catch (error) {
        // If the breaker is now open, the error came from the breaker
        if (breaker.opened) {
          this.monitoring.recordCircuitEvent('reject');
        }
        throw error;
      }
    } catch (error) {
      const exception = this.toHttpException(
        error,
        request.timeoutController,
        options,
      );
      outcome = this.toUpstreamOutcome(exception);
      throw exception;
    } finally {
      this.monitoring.recordPythonUpstream({
        operation: `${method} ${path}`,
        statusCode,
        durationMs: Date.now() - startedAt,
        outcome,
      });
      request.dispose();
    }
  }

  // ── Request context helpers ──────────────────────────────────────────────

  private createRequestContext(options: PythonRequestOptions): {
    signal: AbortSignal;
    timeoutController: AbortController;
    dispose: () => void;
  } {
    const timeoutController = new AbortController();
    const timeout = setTimeout(
      () => timeoutController.abort(),
      options.timeoutMs ?? this.defaultTimeoutMs,
    );
    const signal = this.anySignal([
      timeoutController.signal,
      ...(options.signal ? [options.signal] : []),
    ]);

    return {
      signal,
      timeoutController,
      dispose: () => clearTimeout(timeout),
    };
  }

  private correlationHeaders(
    options: PythonRequestOptions,
  ): Record<string, string> {
    return Object.fromEntries(
      Object.entries({
        'x-request-id': options.requestId,
        'x-agent-run-id': options.runId,
        traceparent: options.traceparent,
        tracestate: options.tracestate,
      }).filter((entry): entry is [string, string] => Boolean(entry[1])),
    );
  }

  private toHttpException(
    error: unknown,
    timeoutController: AbortController,
    options: PythonRequestOptions,
  ): BadGatewayException | GatewayTimeoutException {
    if (
      error instanceof BadGatewayException ||
      error instanceof GatewayTimeoutException
    ) {
      return error;
    }
    if (error instanceof Error && error.name === 'AbortError') {
      if (timeoutController.signal.aborted && !options.signal?.aborted) {
        return new GatewayTimeoutException({
          code: 'timeout',
          message: 'Python backend request timed out',
        });
      }
      return new BadGatewayException({
        code: 'cancelled',
        message: 'Python backend request was cancelled',
      });
    }
    return new BadGatewayException({
      code: 'upstream_error',
      message: 'Python backend is unavailable',
      detail: error instanceof Error ? error.message : String(error),
    });
  }

  private async parseResponse(response: Response): Promise<unknown> {
    const contentType = response.headers.get('content-type') ?? '';
    if (contentType.includes('application/json')) {
      try {
        return await response.json();
      } catch (error) {
        throw new BadGatewayException({
          code: 'invalid_upstream_response',
          message: 'Python backend returned invalid JSON',
          detail: error instanceof Error ? error.message : String(error),
        });
      }
    }
    const text = await response.text();
    return text ? { text } : null;
  }

  private async *readEventStream<T>(
    body: ReadableStream<Uint8Array>,
  ): AsyncGenerator<T> {
    const reader = body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    try {
      while (true) {
        const { value, done } = await reader.read();
        if (done) {
          break;
        }

        buffer += decoder.decode(value, { stream: true });
        const events = this.drainStreamBuffer(buffer);
        buffer = events.remainder;
        for (const event of events.items) {
          yield event as T;
        }
      }

      buffer += decoder.decode();
      const finalEvents = this.drainStreamBuffer(buffer, true);
      for (const event of finalEvents.items) {
        yield event as T;
      }
    } finally {
      reader.releaseLock();
    }
  }

  private drainStreamBuffer(
    input: string,
    flush = false,
  ): { items: unknown[]; remainder: string } {
    const items: unknown[] = [];
    let buffer = input;

    while (true) {
      const separator = this.findEventSeparator(buffer);
      if (!separator) {
        break;
      }
      const raw = buffer.slice(0, separator.index);
      buffer = buffer.slice(separator.index + separator.length);
      const parsed = this.parseStreamFrame(raw);
      if (parsed !== undefined) {
        items.push(parsed);
      }
    }

    if (flush && buffer.trim()) {
      const parsed = this.parseStreamFrame(buffer);
      if (parsed !== undefined) {
        items.push(parsed);
      }
      buffer = '';
    }

    return { items, remainder: buffer };
  }

  private findEventSeparator(
    value: string,
  ): { index: number; length: number } | null {
    const crlf = value.indexOf('\r\n\r\n');
    const lf = value.indexOf('\n\n');
    if (crlf < 0 && lf < 0) {
      return null;
    }
    if (crlf >= 0 && (lf < 0 || crlf < lf)) {
      return { index: crlf, length: 4 };
    }
    return { index: lf, length: 2 };
  }

  private parseStreamFrame(raw: string): unknown {
    const trimmed = raw.trim();
    if (!trimmed) {
      return undefined;
    }

    const dataLines = raw
      .split(/\r?\n/)
      .filter((line) => line.startsWith('data:'))
      .map((line) => line.slice(5).trimStart());
    const payload = dataLines.length ? dataLines.join('\n') : trimmed;
    if (!payload || payload === '[DONE]') {
      return undefined;
    }

    try {
      return JSON.parse(payload);
    } catch (error) {
      throw new BadGatewayException({
        code: 'invalid_upstream_stream_event',
        message: 'Python backend returned an invalid stream event',
        detail: error instanceof Error ? error.message : String(error),
      });
    }
  }

  private toUpstreamOutcome(
    error: BadGatewayException | GatewayTimeoutException,
  ): 'timeout' | 'cancelled' | 'upstream_error' {
    const response = error.getResponse();
    const code =
      response && typeof response === 'object' && 'code' in response
        ? String((response as { code: unknown }).code)
        : undefined;

    if (code === 'timeout') {
      return 'timeout';
    }
    if (code === 'cancelled') {
      return 'cancelled';
    }
    return 'upstream_error';
  }

  private buildUrl(path: string, query?: Record<string, QueryValue>): string {
    const normalizedPath = path.startsWith('/') ? path : `/${path}`;
    const url = new URL(`${this.baseUrl}${normalizedPath}`);
    for (const [key, value] of Object.entries(query ?? {})) {
      if (value !== undefined && value !== null && value !== '') {
        url.searchParams.set(key, String(value));
      }
    }
    return url.toString();
  }

  private normalizeBaseUrl(value: string): string {
    return value.endsWith('/') ? value.slice(0, -1) : value;
  }

  private anySignal(signals: AbortSignal[]): AbortSignal {
    const controller = new AbortController();
    const abort = () => controller.abort();

    for (const signal of signals) {
      if (signal.aborted) {
        controller.abort();
        break;
      }
      signal.addEventListener('abort', abort, { once: true });
    }

    return controller.signal;
  }

  private readBoolean(value: string | undefined, fallback: boolean): boolean {
    if (value === undefined) {
      return fallback;
    }
    return ['1', 'true', 'yes', 'on'].includes(value.trim().toLowerCase());
  }
}
