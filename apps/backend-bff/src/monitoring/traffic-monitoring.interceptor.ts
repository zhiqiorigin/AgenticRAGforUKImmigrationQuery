import {
  CallHandler,
  ExecutionContext,
  Injectable,
  NestInterceptor,
} from '@nestjs/common';
import { Observable, throwError } from 'rxjs';
import { catchError, tap } from 'rxjs/operators';
import { TrafficMonitoringService } from './traffic-monitoring.service';

@Injectable()
export class TrafficMonitoringInterceptor implements NestInterceptor {
  constructor(private readonly monitoring: TrafficMonitoringService) {}

  intercept(context: ExecutionContext, next: CallHandler): Observable<unknown> {
    const request = context.switchToHttp().getRequest();
    const response = context.switchToHttp().getResponse();
    const startedAt = Date.now();

    return next.handle().pipe(
      tap(() => {
        this.monitoring.recordHttpRequest({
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
        this.monitoring.recordHttpRequest({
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
