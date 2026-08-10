import {
  CanActivate,
  ExecutionContext,
  ForbiddenException,
  Injectable,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';

@Injectable()
export class OperationsAccessGuard implements CanActivate {
  constructor(private readonly config: ConfigService) {}

  canActivate(context: ExecutionContext): boolean {
    const enabled = ['1', 'true', 'yes', 'on'].includes(
      (this.config.get<string>('DEV_OPERATIONS_ENABLED') ?? '')
        .trim()
        .toLowerCase(),
    );
    const roles: string[] =
      context.switchToHttp().getRequest()?.user?.roles ?? [];
    if (!enabled || (!roles.includes('admin') && !roles.includes('operator'))) {
      throw new ForbiddenException({
        code: 'operations_access_denied',
        message: 'Operations monitoring is not enabled for this session.',
      });
    }
    return true;
  }
}
