import { ForbiddenException } from '@nestjs/common';
import type { ConfigService } from '@nestjs/config';
import type { ExecutionContext } from '@nestjs/common';
import { OperationsAccessGuard } from './operations-access.guard';

function context(roles: string[]) {
  return {
    switchToHttp: () => ({ getRequest: () => ({ user: { roles } }) }),
  } as unknown as ExecutionContext;
}

describe('OperationsAccessGuard', () => {
  it('denies access unless the explicit development flag is enabled', () => {
    const guard = new OperationsAccessGuard({
      get: () => 'false',
    } as unknown as ConfigService);
    expect(() => guard.canActivate(context(['admin']))).toThrow(
      ForbiddenException,
    );
  });

  it('requires an operator role even with the flag', () => {
    const guard = new OperationsAccessGuard({
      get: () => 'true',
    } as unknown as ConfigService);
    expect(() => guard.canActivate(context(['user']))).toThrow(
      ForbiddenException,
    );
    expect(guard.canActivate(context(['operator']))).toBe(true);
  });
});
