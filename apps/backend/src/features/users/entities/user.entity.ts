/**
 * 用户实体
 */
export class User {
  id: string;
  username: string;
  email: string;
  password?: string; // 不应该返回给前端
  avatar?: string;
  bio?: string;
  role: 'user' | 'admin' | 'moderator';
  status: 'active' | 'inactive' | 'banned';
  createdAt: Date;
  updatedAt: Date;
  lastLoginAt?: Date;
}

/**
 * 用户配置文件
 */
export class UserProfile {
  userId: string;
  preferences: {
    theme: 'light' | 'dark';
    notifications: boolean;
    language: string;
  };
  metadata?: Record<string, any>;
}
