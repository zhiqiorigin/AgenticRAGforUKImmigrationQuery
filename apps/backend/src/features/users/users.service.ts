import { Injectable } from '@nestjs/common';
import { CreateUserDto, UpdateUserDto, UserResponseDto } from './dto/user.dto';
import { User } from './entities/user.entity';

/**
 * 用户服务 - 处理用户相关业务逻辑
 */
@Injectable()
export class UsersService {
  // TODO: 使用真实数据库替换
  private users: Map<string, User> = new Map();

  /**
   * 创建用户
   */
  async create(createUserDto: CreateUserDto): Promise<User> {
    const id = this.generateId();
    
    // TODO: 密码加密
    const user: User = {
      id,
      username: createUserDto.username,
      email: createUserDto.email,
      password: createUserDto.password, // 应该被加密
      avatar: createUserDto.avatar,
      bio: createUserDto.bio,
      role: 'user',
      status: 'active',
      createdAt: new Date(),
      updatedAt: new Date(),
    };

    this.users.set(id, user);
    return this.sanitizeUser(user);
  }

  /**
   * 获取所有用户
   */
  async findAll(): Promise<User[]> {
    return Array.from(this.users.values()).map(user => this.sanitizeUser(user));
  }

  /**
   * 根据 ID 获取用户
   */
  async findById(id: string): Promise<User | null> {
    const user = this.users.get(id);
    return user ? this.sanitizeUser(user) : null;
  }

  /**
   * 根据邮箱获取用户
   */
  async findByEmail(email: string): Promise<User | null> {
    const user = Array.from(this.users.values()).find(u => u.email === email);
    return user ? this.sanitizeUser(user) : null;
  }

  /**
   * 根据用户名获取用户
   */
  async findByUsername(username: string): Promise<User | null> {
    const user = Array.from(this.users.values()).find(u => u.username === username);
    return user ? this.sanitizeUser(user) : null;
  }

  /**
   * 更新用户
   */
  async update(id: string, updateUserDto: UpdateUserDto): Promise<User> {
    const user = this.users.get(id);
    
    if (!user) {
      throw new Error('User not found');
    }

    const updatedUser = {
      ...user,
      ...updateUserDto,
      updatedAt: new Date(),
    };

    this.users.set(id, updatedUser);
    return this.sanitizeUser(updatedUser);
  }

  /**
   * 删除用户
   */
  async delete(id: string): Promise<void> {
    this.users.delete(id);
  }

  /**
   * 更新最后登录时间
   */
  async updateLastLogin(id: string): Promise<void> {
    const user = this.users.get(id);
    if (user) {
      user.lastLoginAt = new Date();
      this.users.set(id, user);
    }
  }

  /**
   * 检查用户名是否存在
   */
  async isUsernameTaken(username: string): Promise<boolean> {
    return Array.from(this.users.values()).some(u => u.username === username);
  }

  /**
   * 检查邮箱是否存在
   */
  async isEmailTaken(email: string): Promise<boolean> {
    return Array.from(this.users.values()).some(u => u.email === email);
  }

  /**
   * 移除敏感信息
   */
  private sanitizeUser(user: User): User {
    const { password, ...sanitized } = user;
    return sanitized as User;
  }

  private generateId(): string {
    return `USER-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
  }
}
