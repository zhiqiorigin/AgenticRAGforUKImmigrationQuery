import {
  BadGatewayException,
  GatewayTimeoutException,
  Injectable,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';

type QueryValue = string | number | boolean | null | undefined;

@Injectable()
export class PythonBackendClient {
  private readonly baseUrl: string;
  private readonly timeoutMs: number;

  constructor(private readonly configService: ConfigService) {
    this.baseUrl = this.normalizeBaseUrl(
      this.configService.get<string>('PYTHON_BACKEND_URL') ??
        'http://localhost:8000',
    );
    this.timeoutMs = Number(
      this.configService.get<string>('PYTHON_BACKEND_TIMEOUT_MS') ?? 30000,
    );
  }

  get<T = unknown>(path: string, query?: Record<string, QueryValue>) {
    return this.request<T>('GET', path, { query });
  }

  post<T = unknown>(path: string, body?: unknown) {
    return this.request<T>('POST', path, { body });
  }

  delete<T = unknown>(path: string) {
    return this.request<T>('DELETE', path);
  }

  async upload<T = unknown>(
    path: string,
    file: Express.Multer.File,
    fields: Record<string, QueryValue> = {},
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

    return this.request<T>('POST', path, { body: formData });
  }

  private async request<T>(
    method: string,
    path: string,
    options: {
      body?: unknown;
      query?: Record<string, QueryValue>;
    } = {},
  ): Promise<T> {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), this.timeoutMs);
    const url = this.buildUrl(path, options.query);

    try {
      const headers: HeadersInit = {};
      let body: BodyInit | undefined;

      if (options.body instanceof FormData) {
        body = options.body;
      } else if (options.body !== undefined) {
        headers['content-type'] = 'application/json';
        body = JSON.stringify(options.body);
      }

      const response = await fetch(url, {
        method,
        headers,
        body,
        signal: controller.signal,
      });
      const payload = await this.parseResponse(response);

      if (!response.ok) {
        throw new BadGatewayException({
          message: 'Python backend request failed',
          statusCode: response.status,
          upstream: payload,
        });
      }

      return payload as T;
    } catch (error) {
      if (error instanceof BadGatewayException) {
        throw error;
      }
      if (error instanceof Error && error.name === 'AbortError') {
        throw new GatewayTimeoutException('Python backend request timed out');
      }
      throw new BadGatewayException({
        message: 'Python backend is unavailable',
        detail: error instanceof Error ? error.message : String(error),
      });
    } finally {
      clearTimeout(timeout);
    }
  }

  private async parseResponse(response: Response): Promise<unknown> {
    const contentType = response.headers.get('content-type') ?? '';
    if (contentType.includes('application/json')) {
      return response.json();
    }
    const text = await response.text();
    return text ? { text } : null;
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
}
