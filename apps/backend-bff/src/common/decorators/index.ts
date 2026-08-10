import { createParamDecorator, ExecutionContext } from '@nestjs/common';

/**
 * get request ID decorator
 */
export const RequestId = createParamDecorator(
  (data: unknown, ctx: ExecutionContext) => {
    const request = ctx.switchToHttp().getRequest();
    return request.requestId;
  },
);
/**
 * get current User decorator
 */
export const CurrentUser = createParamDecorator(
  (data: unknown, ctx: ExecutionContext) => {
    const request = ctx.switchToHttp().getRequest();

    if (request.user) return request.user;

    // only user in development environment
    // attention: make sure you have set NODE_ENV= development
    const isProduction = process.env.NODE_ENV === 'production';

    if (!isProduction) {
      return {
        id: 'dev-user-1',
        username: 'Developer',
        roles: ['admin'],
      };
    }

    return null;
  },
);

/**
 * get IP ardress decorator
 */
export const IpAddress = createParamDecorator(
  (data: unknown, ctx: ExecutionContext) => {
    const request = ctx.switchToHttp().getRequest();
    // 兼容反向代理场景 (x-forwarded-for)
    return (
      request.headers['x-forwarded-for'] ||
      request.ip ||
      request.connection.remoteAddress
    );
  },
);
