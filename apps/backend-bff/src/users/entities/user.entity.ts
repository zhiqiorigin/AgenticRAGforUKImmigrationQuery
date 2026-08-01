import { CurrentUser } from '../../auth/types/current-user.type';

export interface UserProfile extends CurrentUser {
  preferences: {
    locale?: string;
    defaultCategory?: string;
    streamResponses: boolean;
  };
  createdAt: string;
  updatedAt: string;
}
