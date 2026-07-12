export type UserRole = 'user' | 'admin' | 'operator';

export interface CurrentUser {
  id: string;
  email?: string;
  displayName?: string;
  roles: UserRole[];
  plan?: 'free' | 'pro' | 'internal';
  anonymous?: boolean;
}

export function createDevelopmentUser(): CurrentUser {
  return {
    id: process.env.BFF_DEV_USER_ID || 'dev-user-1',
    email: process.env.BFF_DEV_USER_EMAIL,
    displayName: process.env.BFF_DEV_USER_NAME || 'Developer',
    roles: ['admin'],
    plan: 'internal',
    anonymous: true,
  };
}
