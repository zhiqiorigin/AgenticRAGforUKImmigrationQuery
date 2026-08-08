import {
  CanActivate,
  ExecutionContext,
  Injectable,
  UnauthorizedException,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { JwtService } from '@nestjs/jwt';
import {
  createDevelopmentUser,
  CurrentUser,
  JwtUserPayload,
} from '../types/current-user.type';

type RequestWithUser = {
  user?: CurrentUser;
  headers: Record<string, string | undefined>;
};

@Injectable()
export class AuthGuard implements CanActivate {
  constructor(
    private readonly config: ConfigService,
    private readonly jwtService: JwtService,
  ) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const request = context.switchToHttp().getRequest<RequestWithUser>();
    const singleUserMode = this.readBoolean(
      this.config.get<string>('DEV_SINGLE_USER_MODE'),
      true,
    );

    if (singleUserMode) {
      request.user = createDevelopmentUser({
        id: this.config.get<string>('DEFAULT_USER_ID')?.trim(),
        email: this.config.get<string>('DEFAULT_USER_EMAIL')?.trim(),
        displayName: this.config.get<string>('DEFAULT_USER_NAME')?.trim(),
      });
      return true;
    }

    request.user = await this.authenticateFromToken(request);
    return true;
  }

  private async authenticateFromToken(
    request: RequestWithUser,
  ): Promise<CurrentUser> {
    const token = this.extractBearerToken(
      request.headers['authorization'] ?? '',
    );

    if (!token) {
      throw new UnauthorizedException({
        code: 'missing_token',
        message: 'Authorization header is missing or malformed',
      });
    }

    let payload: JwtUserPayload;
    try {
      payload = await this.jwtService.verifyAsync<JwtUserPayload>(token);
    } catch (error) {
      const name =
        error && typeof error === 'object' && 'name' in error
          ? String((error as { name: unknown }).name)
          : 'Error';

      if (name === 'TokenExpiredError') {
        throw new UnauthorizedException({
          code: 'expired_token',
          message: 'Access token has expired',
        });
      }
      if (name === 'JsonWebTokenError') {
        throw new UnauthorizedException({
          code: 'invalid_token',
          message: 'Access token is invalid',
        });
      }
      throw new UnauthorizedException({
        code: 'invalid_token',
        message: 'Token verification failed',
      });
    }

    if (!payload.sub) {
      throw new UnauthorizedException({
        code: 'invalid_token',
        message: 'Token payload is missing the subject (sub) claim',
      });
    }

    return {
      id: payload.sub,
      email: payload.email,
      displayName: payload.name,
      roles: payload.roles ?? ['user'],
      plan: (payload.plan as CurrentUser['plan']) ?? 'free',
    };
  }

  private extractBearerToken(header: string): string | null {
    if (!header || typeof header !== 'string') {
      return null;
    }

    const trimmed = header.trim();
    if (!trimmed.toLowerCase().startsWith('bearer ')) {
      return null;
    }

    const token = trimmed.slice(7).trim();
    return token || null;
  }

  private readBoolean(value: string | undefined, fallback: boolean): boolean {
    if (value === undefined) {
      return fallback;
    }
    return ['1', 'true', 'yes', 'on'].includes(value.trim().toLowerCase());
  }
}
