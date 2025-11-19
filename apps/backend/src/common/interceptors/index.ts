import {
  Injectable,
  NestInterceptor,
  ExecutionContext,
  CallHandler,
  Logger,
} from '@nestjs/common';
import { Observable } from 'rxjs';
import { tap, catchError } from 'rxjs/operators';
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
    const { method, url, body } = request;
    const requestId = request.headers['x-request-id'] || generateRequestId();
    const startTime = Date.now();

    request.requestId = requestId;

    this.logger.log(
      `[${requestId}] ${method} ${url} - ${JSON.stringify(body || {})}`,
    );

    return next.handle().pipe(
      tap((data) => {
        const duration = Date.now() - startTime;
        this.logger.log(`[${requestId}] Response (${duration}ms)`, data);
      }),
      catchError((error) => {
        const duration = Date.now() - startTime;
        this.logger.error(
          `[${requestId}] Error (${duration}ms): ${error.message}`,
          error.stack,
        );
        throw error;
      }),
    );
  }
}

/**
 * 响应转换拦截器 - 统一 API 响应格式
 */
@Injectable()
export class TransformInterceptor implements NestInterceptor {
  intercept(context: ExecutionContext, next: CallHandler): Observable<ApiResponse> {
    const request = context.switchToHttp().getRequest();
    const requestId = request.requestId;

    return next.handle().pipe(
      tap((data) => {
        const response = context.switchToHttp().getResponse();
        
        // 如果已经是 ApiResponse 格式，直接返回
        if (data && typeof data === 'object' && 'code' in data) {
          return;
        }

        // 转换为标准 ApiResponse 格式
        const transformedResponse: ApiResponse = {
          code: '0',
          message: 'Success',
          data,
          timestamp: Date.now(),
          requestId,
        };

        response.json(transformedResponse);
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
