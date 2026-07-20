import { ExecutionContext, UnauthorizedException } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { AuthGuard } from './auth.guard';

function contextFor(request: Record<string, unknown>): ExecutionContext {
  return {
    switchToHttp: () => ({ getRequest: () => request }),
  } as unknown as ExecutionContext;
}

describe('AuthGuard', () => {
  it('injects the configured default user and ignores client identity headers', () => {
    const values: Record<string, string> = {
      DEV_SINGLE_USER_MODE: 'true',
      DEFAULT_USER_ID: '00000000-0000-4000-8000-000000000099',
      DEFAULT_USER_NAME: 'Development user',
    };
    const config = {
      get: (key: string) => values[key],
    } as ConfigService;
    const request = {
      headers: { 'x-user-id': 'attacker-controlled-user' },
    };

    expect(new AuthGuard(config).canActivate(contextFor(request))).toBe(true);
    expect(request).toEqual(
      expect.objectContaining({
        user: expect.objectContaining({
          id: values.DEFAULT_USER_ID,
          displayName: values.DEFAULT_USER_NAME,
        }),
      }),
    );
  });

  it('rejects requests when single-user mode is disabled', () => {
    const config = {
      get: (key: string) =>
        key === 'DEV_SINGLE_USER_MODE' ? 'false' : undefined,
    } as ConfigService;

    expect(() =>
      new AuthGuard(config).canActivate(contextFor({})),
    ).toThrow(UnauthorizedException);
  });
});
