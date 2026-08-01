import { createParamDecorator, ExecutionContext } from '@nestjs/common';
import { createDevelopmentUser, CurrentUser } from '../types/current-user.type';

export const CurrentUserContext = createParamDecorator(
  (_data: unknown, ctx: ExecutionContext): CurrentUser => {
    const request = ctx.switchToHttp().getRequest<{ user?: CurrentUser }>();
    return request.user ?? createDevelopmentUser();
  },
);
