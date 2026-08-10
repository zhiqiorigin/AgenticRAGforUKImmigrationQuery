import { Injectable } from '@nestjs/common';
import { PythonBackendClient } from '../python/python-backend.client';

export type HealthStatus = 'ok' | 'degraded' | 'unavailable';

export interface BffHealth {
  status: 'ok';
  service: string;
  uptimeSeconds: number;
  timestamp: string;
}

export interface PythonHealth {
  status: HealthStatus;
  service: 'python';
  reachable: boolean;
  latencyMs: number;
  timestamp: string;
  upstream?: unknown;
  error?: {
    code: string;
    message: string;
  };
  circuit: {
    requestBreaker: { opened: boolean; halfOpen: boolean; closed: boolean };
    streamBreaker: { opened: boolean; halfOpen: boolean; closed: boolean };
  };
}

@Injectable()
export class HealthService {
  constructor(private readonly pythonBackend: PythonBackendClient) {}

  bffHealth(): BffHealth {
    return {
      status: 'ok',
      service: 'uk-visa-helper-bff',
      uptimeSeconds: Math.floor(process.uptime()),
      timestamp: new Date().toISOString(),
    };
  }

  async pythonHealth(): Promise<PythonHealth> {
    const startedAt = Date.now();
    const circuit = this.pythonBackend.circuitStatus();
    try {
      const upstream = await this.pythonBackend.get('/health', undefined, {
        timeoutMs: 2000,
      });

      return {
        status: 'ok',
        service: 'python',
        reachable: true,
        latencyMs: Date.now() - startedAt,
        timestamp: new Date().toISOString(),
        upstream,
        circuit,
      };
    } catch (error) {
      return {
        status: this.isTimeout(error) ? 'degraded' : 'unavailable',
        service: 'python',
        reachable: false,
        latencyMs: Date.now() - startedAt,
        timestamp: new Date().toISOString(),
        circuit,
        error: {
          code: this.errorCode(error),
          message: this.errorMessage(error),
        },
      };
    }
  }

  private isTimeout(error: unknown): boolean {
    return this.errorCode(error) === 'timeout';
  }

  private errorCode(error: unknown): string {
    const response =
      typeof (error as { getResponse?: () => unknown })?.getResponse ===
      'function'
        ? (error as { getResponse: () => unknown }).getResponse()
        : undefined;

    return response && typeof response === 'object' && 'code' in response
      ? String((response as { code: unknown }).code)
      : 'upstream_error';
  }

  private errorMessage(error: unknown): string {
    const response =
      typeof (error as { getResponse?: () => unknown })?.getResponse ===
      'function'
        ? (error as { getResponse: () => unknown }).getResponse()
        : undefined;

    if (response && typeof response === 'object' && 'message' in response) {
      return String((response as { message: unknown }).message);
    }
    return error instanceof Error
      ? error.message
      : 'Python health check failed';
  }
}
