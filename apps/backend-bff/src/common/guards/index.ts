import { Injectable, CanActivate, ExecutionContext } from '@nestjs/common';

/**
 * 速率限制守卫
 */
@Injectable()
export class RateLimitGuard implements CanActivate {
  private requestCounts = new Map<string, { count: number; resetTime: number }>();
  private readonly maxRequests = 100;
  private readonly windowMs = 60000; // 1 分钟

  canActivate(context: ExecutionContext): boolean {
    const request = context.switchToHttp().getRequest();
    const identifier = request.user?.id || request.ip;
    
    const now = Date.now();
    const record = this.requestCounts.get(identifier);

    if (record && now < record.resetTime) {
      if (record.count >= this.maxRequests) {
        return false;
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
}
