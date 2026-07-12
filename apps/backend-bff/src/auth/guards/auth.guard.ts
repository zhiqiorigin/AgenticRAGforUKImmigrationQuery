import { CanActivate, ExecutionContext, Injectable } from '@nestjs/common';
import { createDevelopmentUser, CurrentUser } from '../types/current-user.type';

type RequestWithUser = {
  headers: Record<string, string | string[] | undefined>;
  user?: CurrentUser;
};

@Injectable()
export class AuthGuard implements CanActivate {
  canActivate(context: ExecutionContext): boolean {
    const request = context.switchToHttp().getRequest<RequestWithUser>();
    request.user = request.user ?? this.resolveUser(request);
    return true;
  }

  private resolveUser(request: RequestWithUser): CurrentUser {
    const userId = this.firstHeader(request.headers['x-user-id']);
    const email = this.firstHeader(request.headers['x-user-email']);
    const displayName = this.firstHeader(request.headers['x-user-name']);

    if (userId) {
      return {
        id: userId,
        email,
        displayName,
        roles: ['user'],
        plan: 'free',
      };
    }

    return createDevelopmentUser();
  }

  private firstHeader(value: string | string[] | undefined): string | undefined {
    return Array.isArray(value) ? value[0] : value;
  }
}
