import {
  Injectable,
  NestInterceptor,
  ExecutionContext,
  CallHandler,
  Logger,
} from '@nestjs/common';
import { Observable } from 'rxjs';
import { tap, catchError, map } from 'rxjs/operators';
import { generateRequestId } from '../utils';
import { ApiResponse } from '../types';

/**
 * 请求日志拦截器
 */
@Injectable()
export class LoggingInterceptor implements NestInterceptor {
  private readonly logger = new Logger(LoggingInterceptor.name);

  intercept(context: ExecutionContext, next: CallHandler): Observable<any> {
    const request = context.switchToHttp().getRequest();
    const { method, url } = request;
    const requestId =
      request.requestId ||
      request.headers['x-request-id'] ||
      generateRequestId();
    const startTime = Date.now();

    request.requestId = requestId;

    this.logger.log(
      JSON.stringify({
        event: 'http.request.started',
        requestId,
        method,
        path: url,
      }),
    );

    return next.handle().pipe(
      tap(() => {
        const duration = Date.now() - startTime;
        this.logger.log(
          JSON.stringify({
            event: 'http.request.completed',
            requestId,
            method,
            path: url,
            durationMs: duration,
          }),
        );
      }),
      catchError((error) => {
        const duration = Date.now() - startTime;
        this.logger.error(
          JSON.stringify({
            event: 'http.request.failed',
            requestId,
            method,
            path: url,
            durationMs: duration,
            errorType: error?.constructor?.name ?? 'Error',
          }),
        );
        throw error;
      }),
    );
  }
}

/**
 * 请求 ID 拦截器
 */
@Injectable()
export class RequestIdInterceptor implements NestInterceptor {
  intercept(context: ExecutionContext, next: CallHandler): Observable<any> {
    const request = context.switchToHttp().getRequest();
    const response = context.switchToHttp().getResponse();

    const requestId = request.headers['x-request-id'] || generateRequestId();
    request.requestId = requestId;

    response.setHeader('x-request-id', requestId);

    return next.handle();
  }
}

/**
 * 统一响应格式拦截器
 */
@Injectable()
export class TransformInterceptor<T>
  implements NestInterceptor<T, ApiResponse<T>>
{
  intercept(
    context: ExecutionContext,
    next: CallHandler,
  ): Observable<ApiResponse<T>> {
    const request = context.switchToHttp().getRequest();
    const requestId =
      request.requestId ||
      request.headers['x-request-id'] ||
      generateRequestId();

    return next.handle().pipe(
      map((data) => {
        // 如果数据已经是 ApiResponse 结构，则直接返回（避免重复包装）
        if (
          data &&
          data.code &&
          data.message &&
          typeof data.timestamp === 'number'
        ) {
          return data;
        }

        return {
          code: 'SUCCESS',
          message: 'Operation successful',
          data: data,
          timestamp: Date.now(),
          requestId: requestId,
        };
      }),
    );
  }
}
