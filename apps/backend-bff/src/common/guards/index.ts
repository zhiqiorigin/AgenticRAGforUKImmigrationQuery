import {
  Injectable,
  CanActivate,
  ExecutionContext,
  HttpException,
  HttpStatus,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';

/**
 * Sliding-window rate limit guard.
 * Limits requests per identifier (user ID or IP) within a configurable window.
 */
@Injectable()
export class RateLimitGuard implements CanActivate {
  private readonly requestCounts = new Map<
    string,
    { count: number; resetTime: number }
  >();
  private readonly maxRequests: number;
  private readonly windowMs: number;
  private readonly enabled: boolean;

  constructor(private readonly config: ConfigService) {
    this.enabled = this.readBoolean(
      this.config.get<string>('RATE_LIMIT_ENABLED'),
      true,
    );
    this.maxRequests = this.readPositiveNumber(
      this.config.get<string>('RATE_LIMIT_MAX_RPS'),
      100,
    );
    this.windowMs = this.readPositiveNumber(
      this.config.get<string>('RATE_LIMIT_WINDOW_MS'),
      60_000,
    );
  }

  canActivate(context: ExecutionContext): boolean {
    if (!this.enabled) return true;

    const request = context.switchToHttp().getRequest();
    const identifier = request.user?.id || request.ip || 'unknown';

    const now = Date.now();
    const record = this.requestCounts.get(identifier);

    if (record && now < record.resetTime) {
      if (record.count >= this.maxRequests) {
        throw new HttpException(
          {
            code: 'RATE_LIMIT_EXCEEDED',
            message: 'Too many requests. Please try again later.',
            retryAfterMs: record.resetTime - now,
          },
          HttpStatus.TOO_MANY_REQUESTS,
        );
      }
      record.count++;
    } else {
      this.requestCounts.set(identifier, {
        count: 1,
        resetTime: now + this.windowMs,
      });
    }

    return true;
  }

  private readBoolean(value: string | undefined, fallback: boolean): boolean {
    if (value === undefined) return fallback;
    return ['1', 'true', 'yes', 'on'].includes(value.trim().toLowerCase());
  }

  private readPositiveNumber(
    value: string | undefined,
    fallback: number,
  ): number {
    const num = Number(value);
    return Number.isFinite(num) && num > 0 ? num : fallback;
  }
}
