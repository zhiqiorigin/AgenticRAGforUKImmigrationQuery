import {
  CallHandler,
  ExecutionContext,
  Injectable,
  NestInterceptor,
} from '@nestjs/common';
import { Observable, throwError } from 'rxjs';
import { catchError, tap } from 'rxjs/operators';
import { TrafficMetricsService } from './traffic-metrics.service';

@Injectable()
export class TrafficMetricsInterceptor implements NestInterceptor {
  constructor(private readonly metrics: TrafficMetricsService) {}

  intercept(context: ExecutionContext, next: CallHandler): Observable<unknown> {
    const request = context.switchToHttp().getRequest();
    const response = context.switchToHttp().getResponse();
    const startedAt = Date.now();

    return next.handle().pipe(
      tap(() => {
        this.metrics.record({
          method: request.method,
          path: request.route?.path ?? request.url,
          statusCode: response.statusCode,
          durationMs: Date.now() - startedAt,
          ok: response.statusCode < 400,
        });
      }),
      catchError((error) => {
        const statusCode =
          typeof error?.getStatus === 'function' ? error.getStatus() : 500;
        this.metrics.record({
          method: request.method,
          path: request.route?.path ?? request.url,
          statusCode,
          durationMs: Date.now() - startedAt,
          ok: false,
        });
        return throwError(() => error);
      }),
    );
  }
}
