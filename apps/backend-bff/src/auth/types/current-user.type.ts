export type UserRole = 'user' | 'admin' | 'operator';

export interface CurrentUser {
  id: string;
  email?: string;
  displayName?: string;
  roles: UserRole[];
  plan?: 'free' | 'pro' | 'internal';
  anonymous?: boolean;
}

/**
 * Expected shape of a JWT payload after verification.
 * The issuing auth service controls these claims.
 */
export interface JwtUserPayload {
  sub: string;
  email?: string;
  name?: string;
  roles?: UserRole[];
  plan?: string;
  iat?: number;
  exp?: number;
}

export const DEFAULT_DEVELOPMENT_USER_ID =
  '00000000-0000-4000-8000-000000000001';

export function createDevelopmentUser(
  input: {
    id?: string;
    email?: string;
    displayName?: string;
  } = {},
): CurrentUser {
  return {
    id: input.id || process.env.DEFAULT_USER_ID || DEFAULT_DEVELOPMENT_USER_ID,
    email: input.email ?? process.env.DEFAULT_USER_EMAIL,
    displayName:
      input.displayName ?? process.env.DEFAULT_USER_NAME ?? 'Workspace user',
    roles: ['admin'],
    plan: 'internal',
    anonymous: true,
  };
}
