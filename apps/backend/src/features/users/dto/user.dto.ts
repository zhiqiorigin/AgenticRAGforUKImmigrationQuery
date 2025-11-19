/**
 * 创建用户 DTO
 */
export class CreateUserDto {
  username: string;
  email: string;
  password: string;
  avatar?: string;
  bio?: string;
}

/**
 * 更新用户 DTO
 */
export class UpdateUserDto {
  username?: string;
  email?: string;
  avatar?: string;
  bio?: string;
  role?: 'user' | 'admin' | 'moderator';
  status?: 'active' | 'inactive' | 'banned';
}

/**
 * 用户登录 DTO
 */
export class LoginDto {
  email: string;
  password: string;
}

/**
 * 用户注册 DTO
 */
export class RegisterDto {
  username: string;
  email: string;
  password: string;
  confirmPassword: string;
}

/**
 * 用户响应 DTO (不包含敏感信息)
 */
export class UserResponseDto {
  id: string;
  username: string;
  email: string;
  avatar?: string;
  bio?: string;
  role: string;
  status: string;
  createdAt: Date;
  lastLoginAt?: Date;
}
