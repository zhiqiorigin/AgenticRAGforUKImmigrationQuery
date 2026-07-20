import {
  CanActivate,
  ExecutionContext,
  Injectable,
  UnauthorizedException,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { createDevelopmentUser, CurrentUser } from '../types/current-user.type';

type RequestWithUser = {
  user?: CurrentUser;
};

@Injectable()
export class AuthGuard implements CanActivate {
  constructor(private readonly config: ConfigService) {}

  canActivate(context: ExecutionContext): boolean {
    const request = context.switchToHttp().getRequest<RequestWithUser>();
    const singleUserMode = this.readBoolean(
      this.config.get<string>('DEV_SINGLE_USER_MODE'),
      true,
    );

    if (!singleUserMode) {
      throw new UnauthorizedException({
        code: 'token_auth_not_configured',
        message: 'Token authentication is not configured',
      });
    }

    request.user = createDevelopmentUser({
      id: this.config.get<string>('DEFAULT_USER_ID')?.trim(),
      email: this.config.get<string>('DEFAULT_USER_EMAIL')?.trim(),
      displayName: this.config.get<string>('DEFAULT_USER_NAME')?.trim(),
    });
    return true;
  }

  private readBoolean(value: string | undefined, fallback: boolean): boolean {
    if (value === undefined) {
      return fallback;
    }
    return ['1', 'true', 'yes', 'on'].includes(value.trim().toLowerCase());
  }
}
