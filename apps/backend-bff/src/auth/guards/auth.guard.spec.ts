import { ExecutionContext, UnauthorizedException } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { JwtService } from '@nestjs/jwt';
import { AuthGuard } from './auth.guard';

function contextFor(request: Record<string, unknown>): ExecutionContext {
  return {
    switchToHttp: () => ({ getRequest: () => request }),
  } as unknown as ExecutionContext;
}

function mockJwtService(opts?: {
  verifySuccess?: boolean;
  errorName?: string;
}): JwtService {
  return {
    verifyAsync: jest.fn().mockImplementation(() => {
      if (opts?.verifySuccess === false) {
        const err = new Error('Token error') as Error & { name: string };
        err.name = opts.errorName ?? 'JsonWebTokenError';
        throw err;
      }
      return {
        sub: 'user-1',
        email: 'user@example.com',
        name: 'Test User',
        roles: ['user'],
      };
    }),
  } as unknown as JwtService;
}

describe('AuthGuard', () => {
  describe('single-user dev mode', () => {
    it('injects the configured default user and ignores client identity headers', async () => {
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

      const guard = new AuthGuard(config, mockJwtService());
      await expect(guard.canActivate(contextFor(request))).resolves.toBe(true);
      expect(request).toEqual(
        expect.objectContaining({
          user: expect.objectContaining({
            id: values.DEFAULT_USER_ID,
            displayName: values.DEFAULT_USER_NAME,
          }),
        }),
      );
    });

    it('rejects requests when single-user mode is disabled and no token present', async () => {
      const config = {
        get: (key: string) =>
          key === 'DEV_SINGLE_USER_MODE' ? 'false' : undefined,
      } as ConfigService;

      const guard = new AuthGuard(config, mockJwtService());
      await expect(
        guard.canActivate(contextFor({ headers: {} })),
      ).rejects.toThrow(UnauthorizedException);
    });
  });

  describe('JWT authentication (production mode)', () => {
    it('extracts and verifies a valid Bearer token', async () => {
      const config = {
        get: (key: string) =>
          key === 'DEV_SINGLE_USER_MODE' ? 'false' : undefined,
      } as ConfigService;
      const request = {
        headers: { authorization: 'Bearer valid.jwt.token' },
      };

      const guard = new AuthGuard(
        config,
        mockJwtService({ verifySuccess: true }),
      );
      await guard.canActivate(contextFor(request));

      expect(request).toEqual(
        expect.objectContaining({
          user: expect.objectContaining({
            id: 'user-1',
            email: 'user@example.com',
            displayName: 'Test User',
            roles: ['user'],
          }),
        }),
      );
    });

    it('throws missing_token when Authorization header is absent', async () => {
      const config = {
        get: (key: string) =>
          key === 'DEV_SINGLE_USER_MODE' ? 'false' : undefined,
      } as ConfigService;
      const request = { headers: {} };

      const guard = new AuthGuard(config, mockJwtService());
      await expect(guard.canActivate(contextFor(request))).rejects.toThrow(
        expect.objectContaining({
          response: expect.objectContaining({ code: 'missing_token' }),
        }),
      );
    });

    it('throws missing_token when Authorization header is not Bearer', async () => {
      const config = {
        get: (key: string) =>
          key === 'DEV_SINGLE_USER_MODE' ? 'false' : undefined,
      } as ConfigService;
      const request = {
        headers: { authorization: 'Basic dXNlcjpwYXNz' },
      };

      const guard = new AuthGuard(config, mockJwtService());
      await expect(guard.canActivate(contextFor(request))).rejects.toThrow(
        expect.objectContaining({
          response: expect.objectContaining({ code: 'missing_token' }),
        }),
      );
    });

    it('throws expired_token when JWT is expired', async () => {
      const config = {
        get: (key: string) =>
          key === 'DEV_SINGLE_USER_MODE' ? 'false' : undefined,
      } as ConfigService;
      const request = {
        headers: { authorization: 'Bearer expired.token.here' },
      };

      const guard = new AuthGuard(
        config,
        mockJwtService({
          verifySuccess: false,
          errorName: 'TokenExpiredError',
        }),
      );
      await expect(guard.canActivate(contextFor(request))).rejects.toThrow(
        expect.objectContaining({
          response: expect.objectContaining({ code: 'expired_token' }),
        }),
      );
    });

    it('throws invalid_token when JWT is malformed', async () => {
      const config = {
        get: (key: string) =>
          key === 'DEV_SINGLE_USER_MODE' ? 'false' : undefined,
      } as ConfigService;
      const request = {
        headers: { authorization: 'Bearer not.a.valid.jwt' },
      };

      const guard = new AuthGuard(
        config,
        mockJwtService({
          verifySuccess: false,
          errorName: 'JsonWebTokenError',
        }),
      );
      await expect(guard.canActivate(contextFor(request))).rejects.toThrow(
        expect.objectContaining({
          response: expect.objectContaining({ code: 'invalid_token' }),
        }),
      );
    });

    it('throws invalid_token when payload has no sub claim', async () => {
      const config = {
        get: (key: string) =>
          key === 'DEV_SINGLE_USER_MODE' ? 'false' : undefined,
      } as ConfigService;
      const request = {
        headers: { authorization: 'Bearer token.without.sub' },
      };

      const jwtWithoutSub = {
        verifyAsync: jest.fn().mockResolvedValue({ email: 'user@example.com' }),
      } as unknown as JwtService;

      const guard = new AuthGuard(config, jwtWithoutSub);
      await expect(guard.canActivate(contextFor(request))).rejects.toThrow(
        expect.objectContaining({
          response: expect.objectContaining({ code: 'invalid_token' }),
        }),
      );
    });
  });
});
