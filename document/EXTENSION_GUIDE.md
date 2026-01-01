# 功能模块扩展指南

## 📋 用户管理示例

我为你创建了一个完整的用户管理模块作为示例，展示如何扩展新功能。

### 📁 模块结构

```
features/users/
├── entities/
│   └── user.entity.ts          # 用户实体定义
├── dto/
│   └── user.dto.ts             # 数据传输对象 (DTO)
├── users.service.ts            # 业务逻辑层
├── users.controller.ts         # 控制器层
├── users.module.ts             # 模块定义
└── index.ts                    # 导出文件
```

### 🔗 API 端点

```
POST   /api/users               # 创建用户
GET    /api/users               # 获取所有用户
GET    /api/users/:id           # 获取指定用户
PUT    /api/users/:id           # 更新用户
DELETE /api/users/:id           # 删除用户
```

### 📦 请求/响应示例

**创建用户**
```json
POST /api/users
{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "password123",
  "avatar": "https://...",
  "bio": "Hello, I'm John"
}
```

**用户响应**
```json
{
  "id": "USER-1700000000000-abc123",
  "username": "john_doe",
  "email": "john@example.com",
  "avatar": "https://...",
  "bio": "Hello, I'm John",
  "role": "user",
  "status": "active",
  "createdAt": "2025-11-18T00:00:00.000Z"
}
```

## 🚀 如何添加新的功能模块

假设你要添加 **文章管理** 功能，按照以下步骤：

### 1. 创建目录结构

```bash
mkdir -p src/features/posts/dto
mkdir -p src/features/posts/entities
```

### 2. 创建实体 (entity)

```typescript
// src/features/posts/entities/post.entity.ts
export class Post {
  id: string;
  title: string;
  content: string;
  authorId: string;           // 关联用户
  status: 'draft' | 'published';
  createdAt: Date;
  updatedAt: Date;
}
```

### 3. 创建 DTO

```typescript
// src/features/posts/dto/post.dto.ts
export class CreatePostDto {
  title: string;
  content: string;
  status?: 'draft' | 'published';
}

export class UpdatePostDto {
  title?: string;
  content?: string;
  status?: 'draft' | 'published';
}
```

### 4. 创建 Service

```typescript
// src/features/posts/posts.service.ts
@Injectable()
export class PostsService {
  async create(createPostDto: CreatePostDto, userId: string) {
    // 实现创建逻辑
  }

  async findAll() {
    // 实现查询逻辑
  }

  async findById(id: string) {
    // 实现单条查询逻辑
  }

  async update(id: string, updatePostDto: UpdatePostDto) {
    // 实现更新逻辑
  }

  async delete(id: string) {
    // 实现删除逻辑
  }
}
```

### 5. 创建 Controller

```typescript
// src/features/posts/posts.controller.ts
@Controller('api/posts')
@UseGuards(RateLimitGuard)
@UseInterceptors(LoggingInterceptor)
export class PostsController {
  constructor(private postsService: PostsService) {}

  @Post()
  async create(
    @Body() createPostDto: CreatePostDto,
    @RequestId() requestId: string,
    @CurrentUser() user: any,
  ) {
    return await this.postsService.create(createPostDto, user.id);
  }

  @Get()
  async findAll() {
    return await this.postsService.findAll();
  }

  @Get(':id')
  async findById(@Param('id') id: string) {
    return await this.postsService.findById(id);
  }

  @Put(':id')
  async update(
    @Param('id') id: string,
    @Body() updatePostDto: UpdatePostDto,
  ) {
    return await this.postsService.update(id, updatePostDto);
  }

  @Delete(':id')
  async delete(@Param('id') id: string) {
    return await this.postsService.delete(id);
  }
}
```

### 6. 创建 Module

```typescript
// src/features/posts/posts.module.ts
@Module({
  controllers: [PostsController],
  providers: [PostsService],
  exports: [PostsService],
})
export class PostsModule {}
```

### 7. 在主模块导入

```typescript
// src/app.module.ts
@Module({
  imports: [
    RAGModule,
    UsersModule,
    PostsModule,  // ← 添加这一行
  ],
  // ...
})
export class AppModule {}
```

## 🔐 权限控制示例

在 controller 中使用 `@CurrentUser()` 装饰器进行权限检查：

```typescript
@Put(':id')
async update(
  @Param('id') id: string,
  @Body() updatePostDto: UpdatePostDto,
  @CurrentUser() currentUser: any,
) {
  // 只允许作者或管理员更新
  const post = await this.postsService.findById(id);
  
  if (post.authorId !== currentUser.id && currentUser.role !== 'admin') {
    throw new ForbiddenException('You cannot update this post');
  }

  return await this.postsService.update(id, updatePostDto);
}
```

## 💾 与数据库集成

目前使用内存存储，要集成真实数据库：

### 使用 TypeORM

```bash
npm install @nestjs/typeorm typeorm sqlite3
```

```typescript
// src/features/users/entities/user.entity.ts
import { Entity, PrimaryGeneratedColumn, Column } from 'typeorm';

@Entity()
export class User {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ unique: true })
  username: string;

  @Column({ unique: true })
  email: string;

  // ... 其他字段
}
```

```typescript
// src/features/users/users.module.ts
@Module({
  imports: [TypeOrmModule.forFeature([User])],
  controllers: [UsersController],
  providers: [UsersService],
})
export class UsersModule {}
```

## 📝 总结

**每个功能模块遵循相同的模式：**
1. Entity (数据模型)
2. DTO (数据验证)
3. Service (业务逻辑)
4. Controller (API 路由)
5. Module (依赖注入)

这样的设计使得每个模块都可以**独立开发、测试和维护**！
