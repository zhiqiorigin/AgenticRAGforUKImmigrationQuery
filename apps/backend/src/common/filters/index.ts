import {
  ExceptionFilter,
  Catch,
  ArgumentsHost,
  HttpException,
  HttpStatus,
  Logger,
} from '@nestjs/common';
import { ErrorResponse } from '../types';
import { ERROR_CODES } from '../constants';

/**
 * 全局异常过滤器
 */
@Catch()
export class AllExceptionsFilter implements ExceptionFilter {
  private readonly logger = new Logger(AllExceptionsFilter.name);

  catch(exception: unknown, host: ArgumentsHost) {
    const ctx = host.switchToHttp();
    const response = ctx.getResponse();
    const request = ctx.getRequest();

    let status = HttpStatus.INTERNAL_SERVER_ERROR;
    let errorCode: string = ERROR_CODES.INTERNAL_ERROR;
    let message = 'Internal server error';

    if (exception instanceof HttpException) {
      status = exception.getStatus();
      const exceptionResponse = exception.getResponse();
      
      if (typeof exceptionResponse === 'object') {
        const { message: msg, error } = exceptionResponse as any;
        message = msg || error || 'An error occurred';
      } else {
        message = exceptionResponse as string;
      }

      // 根据 HTTP 状态码映射错误代码
      switch (status) {
        case HttpStatus.BAD_REQUEST:
          errorCode = ERROR_CODES.INVALID_INPUT;
          break;
        case HttpStatus.UNAUTHORIZED:
          errorCode = ERROR_CODES.UNAUTHORIZED;
          break;
        case HttpStatus.FORBIDDEN:
          errorCode = ERROR_CODES.FORBIDDEN;
          break;
        case HttpStatus.NOT_FOUND:
          errorCode = ERROR_CODES.NOT_FOUND;
          break;
      }
    } else if (exception instanceof Error) {
      this.logger.error(exception.message, exception.stack);
      message = exception.message;
    }

    const errorResponse: ErrorResponse = {
      code: errorCode,
      message,
      timestamp: Date.now(),
      path: request.url,
    };

    response.status(status).json(errorResponse);
  }
}

/**
 * HTTP 异常过滤器
 */
@Catch(HttpException)
export class HttpExceptionFilter implements ExceptionFilter {
  private readonly logger = new Logger(HttpExceptionFilter.name);

  catch(exception: HttpException, host: ArgumentsHost) {
    const ctx = host.switchToHttp();
    const response = ctx.getResponse();
    const request = ctx.getRequest();
    const status = exception.getStatus();

    this.logger.warn(
      `HTTP Exception ${status}: ${exception.message}`,
      exception.getResponse(),
    );

    response.status(status).json({
      code: status,
      message: exception.message,
      timestamp: Date.now(),
      path: request.url,
    });
  }
}
