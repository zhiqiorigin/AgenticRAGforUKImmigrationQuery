# Common 模块设计详解

## 📋 概述

`common` 模块是整个后端应用的**基础设施层**，它提供了所有功能模块都需要的通用工具、标准化流程和一致的数据处理方式。

### 核心理念

```
┌─────────────────────────────────────────────────────┐
│                   Applications Layer                 │
│              (features/rag, features/users)         │
└─────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────┐
│                   Common Layer                       │
│      (Guards, Interceptors, Filters, Decorators)    │
└─────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────┐
│              NestJS Framework Layer                  │
│         (Core, Platform-Express, Router, etc)       │
└─────────────────────────────────────────────────────┘
```

**设计原则**：
- 📦 **单一职责**：每个文件只做一件事
- 🔄 **复用性**：所有模块都能使用
- 🔐 **安全性**：提供统一的安全机制
- 📊 **可观测性**：完整的日志和追踪
- 🎯 **一致性**：统一的响应格式和错误处理

---

## 🏗️ 详细模块设计

### 1️⃣ **Guards（守卫）** - 请求前置验证

**文件**：`common/guards/index.ts`

#### 作用
守卫是 NestJS 中的**请求前置验证**机制，在请求到达 Controller 前执行权限检查。

#### 包含的守卫

```typescript
// 1. AuthGuard - 基础认证
implements CanActivate {
  canActivate(context: ExecutionContext): boolean {
    // 检查用户是否已登录
    // 验证 JWT Token / Session
    // 返回 false 则拒绝请求
  }
}

// 2. RolesGuard - 角色权限检查
implements CanActivate {
  canActivate(context: ExecutionContext): boolean {
    // 检查用户角色是否有权访问
    // 例如: 只有 admin 才能删除用户
  }
}

// 3. RateLimitGuard - 速率限制
implements CanActivate {
  canActivate(context: ExecutionContext): boolean {
    // 限制单个用户的请求频率
    // 防止 API 滥用和 DDoS 攻击
    // 维护一个请求计数器，超过限制返回 false
  }
}
```

#### 使用示例

```typescript
// 在 Controller 级别使用
@Controller('api/users')
@UseGuards(RateLimitGuard)  // ← 所有 endpoint 都受限制
export class UsersController {
  
  // 或在方法级别使用
  @Delete(':id')
  @UseGuards(AuthGuard, RolesGuard)  // ← 只有这个方法检查
  delete(@Param('id') id: string) {
    // ...
  }
}
```

#### 为什么这样设计？

| 问题 | 传统做法 | Common 设计 |
|------|---------|-----------|
| 每个 Controller 都要写认证逻辑 | 重复代码 | 使用装饰器 `@UseGuards(AuthGuard)` |
| 权限检查分散在各处 | 难以维护 | 集中在 `common/guards/` |
| 限流机制难以统一 | 每个模块自己实现 | 统一的 `RateLimitGuard` |
| 请求被拒绝，没有日志 | 无法追踪 | 与 Interceptor 配合记录 |

#### 工作流

```
请求来临
    ↓
[Guard] AuthGuard 检查认证? ← 失败则返回 401
    ↓
[Guard] RolesGuard 检查权限? ← 失败则返回 403
    ↓
[Guard] RateLimitGuard 检查限流? ← 失败则返回 429
    ↓
✅ 通过所有守卫，进入 Controller
```

---

### 2️⃣ **Interceptors（拦截器）** - 请求/响应处理

**文件**：`common/interceptors/index.ts`

#### 作用
拦截器是 NestJS 中的**请求/响应中间处理**机制，可以在请求前和响应后执行逻辑。

#### 包含的拦截器

```typescript
// 1. LoggingInterceptor - 日志记录
intercept(context: ExecutionContext, next: CallHandler): Observable {
  // 记录请求信息: method, url, body, user
  // 记录响应时间
  // 记录错误信息
  // 生成唯一的请求 ID 用于追踪
}

// 2. TransformInterceptor - 响应转换
intercept(context: ExecutionContext, next: CallHandler): Observable {
  // 所有响应统一格式化为:
  // {
  //   code: '0',
  //   message: 'Success',
  //   data: {...},
  //   timestamp: 1234567890,
  //   requestId: 'REQ-xxx'
  // }
}

// 3. RequestIdInterceptor - 请求追踪
intercept(context: ExecutionContext, next: CallHandler): Observable {
  // 为每个请求生成唯一 ID
  // 方便日志追踪和调试
  // 在响应头中返回 requestId
}
```

#### 使用示例

```typescript
@Controller('api/users')
@UseInterceptors(LoggingInterceptor)
export class UsersController {
  @Get()
  findAll() {
    return { users: [...] };  // ← 自动转换为标准格式
  }
}

// 响应变成:
// {
//   code: '0',
//   message: 'Success',
//   data: { users: [...] },
//   timestamp: 1700000000000,
//   requestId: 'REQ-1700000000000-abc123'
// }
```

#### 为什么这样设计？

| 问题 | 传统做法 | Common 设计 |
|------|---------|-----------|
| 每个 endpoint 都手动包装响应 | 重复且容易遗漏 | 自动转换，无需手动 |
| 无法追踪用户请求流程 | 日志混乱无序 | 每个请求有唯一 ID |
| 性能问题无法快速定位 | 查日志困难 | 记录每个请求的耗时 |
| 前后端响应格式不统一 | 集成困难 | 强制统一格式 |

#### 执行流程

```
请求进入
    ↓
[Interceptor] RequestIdInterceptor - 生成 requestId
    ↓
[Interceptor] LoggingInterceptor - 记录 "请求开始"
    ↓
→ 执行 Controller 和 Service ←
    ↓
[Interceptor] TransformInterceptor - 统一响应格式
    ↓
[Interceptor] LoggingInterceptor - 记录 "请求结束" 和耗时
    ↓
响应发送到客户端
```

---

### 3️⃣ **Filters（过滤器）** - 全局异常处理

**文件**：`common/filters/index.ts`

#### 作用
过滤器是 NestJS 中的**异常处理**机制，捕获所有未处理的异常并返回标准格式的错误响应。

#### 包含的过滤器

```typescript
// 1. AllExceptionsFilter - 全局异常捕获
@Catch()  // ← 捕获所有异常类型
catch(exception: unknown, host: ArgumentsHost) {
  // HttpException 类型 → 返回对应 HTTP 状态码
  // Error 类型 → 返回 500
  // 其他异常 → 返回 500
  
  // 所有异常都转换为统一格式:
  // {
  //   code: 'INTERNAL_ERROR',
  //   message: 'An error occurred',
  //   timestamp: 1234567890,
  //   path: '/api/users'
  // }
}

// 2. HttpExceptionFilter - HTTP 异常处理
@Catch(HttpException)
catch(exception: HttpException, host: ArgumentsHost) {
  // 只处理 HTTP 异常
  // 记录警告日志（而不是错误日志）
  // 返回 HTTP 状态码和错误信息
}
```

#### 使用示例

```typescript
// 在 app.module.ts 中全局注册
@Module({
  providers: [
    {
      provide: APP_FILTER,
      useClass: AllExceptionsFilter,
    }
  ]
})
export class AppModule {}

// Controller 中抛出异常
@Get(':id')
async getUser(@Param('id') id: string) {
  const user = await this.usersService.findById(id);
  
  if (!user) {
    throw new NotFoundException('User not found');  // ← 自动被过滤器捕获
  }
  
  return user;
}

// 响应自动变成:
// {
//   code: 'NOT_FOUND',
//   message: 'User not found',
//   timestamp: 1700000000000,
//   path: '/api/users/123'
// }
```

#### 为什么这样设计？

| 问题 | 传统做法 | Common 设计 |
|------|---------|-----------|
| 不同 endpoint 异常处理不一致 | 每个都手动 try/catch | 统一过滤器处理 |
| 用户收到不同格式的错误 | 前端难以统一处理 | 所有错误格式统一 |
| 异常信息泄露内部细节 | 安全隐患 | 可以在过滤器中清理信息 |
| 无法跟踪异常发生的位置 | 调试困难 | 过滤器记录完整堆栈 |

#### 执行流程

```
Controller 抛出异常
    ↓
异常不被 Controller 处理
    ↓
[Filter] AllExceptionsFilter 捕获
    ↓
判断异常类型
├─ HttpException → 提取 HTTP 状态码
├─ Error → 返回 500
└─ 其他 → 返回 500
    ↓
转换为标准错误格式
    ↓
记录错误日志
    ↓
返回错误响应给客户端
```

---

### 4️⃣ **Decorators（装饰器）** - 简化代码

**文件**：`common/decorators/index.ts`

#### 作用
装饰器是一种**元编程**技术，可以在不修改函数体的情况下添加功能。

#### 包含的装饰器

```typescript
// 1. @RequestId() - 获取请求 ID
export const RequestId = createParamDecorator(
  (data: unknown, ctx: ExecutionContext) => {
    return ctx.switchToHttp().getRequest().requestId;
  },
);

// 2. @CurrentUser() - 获取当前用户
export const CurrentUser = createParamDecorator(
  (data: unknown, ctx: ExecutionContext) => {
    return ctx.switchToHttp().getRequest().user;
  },
);

// 3. @IpAddress() - 获取客户端 IP
export const IpAddress = createParamDecorator(
  (data: unknown, ctx: ExecutionContext) => {
    const request = ctx.switchToHttp().getRequest();
    return request.ip || request.connection.remoteAddress;
  },
);
```

#### 使用示例

```typescript
// 传统做法 - 冗长且重复
@Get(':id')
async getUser(
  @Param('id') id: string,
  @Req() request: Request,  // ← 需要注入完整 request
) {
  const requestId = request.headers['x-request-id'];
  const user = request.user;
  const ip = request.ip;
  
  console.log(requestId, user, ip);
  
  return await this.usersService.findById(id);
}

// 使用 Common 装饰器 - 简洁清晰
@Get(':id')
async getUser(
  @Param('id') id: string,
  @RequestId() requestId: string,      // ← 直接获取
  @CurrentUser() user: User,           // ← 直接获取
  @IpAddress() ip: string,             // ← 直接获取
) {
  console.log(requestId, user, ip);
  
  return await this.usersService.findById(id);
}
```

#### 为什么这样设计？

| 问题 | 传统做法 | Common 设计 |
|------|---------|-----------|
| 代码冗长重复 | 每个 endpoint 都写同样的提取逻辑 | 使用装饰器，一行代码 |
| 容易出错 | 手动从 request 中提取数据 | 装饰器标准化提取 |
| 代码不够语义化 | `request.headers['x-request-id']` 含义不清 | `@RequestId()` 一目了然 |
| 难以维护 | 修改提取逻辑要改所有地方 | 只需改装饰器定义 |

---

### 5️⃣ **Types（类型）** - 类型定义

**文件**：`common/types/index.ts`

#### 作用
提供所有模块都需要使用的**通用类型定义**，确保类型安全。

#### 定义的类型

```typescript
// 标准 API 响应格式
interface ApiResponse<T = any> {
  code: string;           // 业务码: '0' = 成功
  message: string;        // 人类可读的消息
  data?: T;              // 实际数据
  timestamp: number;     // 响应时间戳
  requestId: string;     // 请求追踪 ID
}

// 分页查询参数
interface PaginationQuery {
  page: number;
  limit: number;
  skip?: number;
}

// 分页响应
interface PaginatedResponse<T> {
  items: T[];            // 数据项
  total: number;         // 总数
  page: number;
  limit: number;
  hasMore: boolean;      // 是否有下一页
}

// 错误响应
interface ErrorResponse {
  code: string;          // 错误码
  message: string;       // 错误信息
  details?: Record<string, any>;  // 详细信息
  timestamp: number;
  path: string;          // 请求路径
}
```

#### 使用示例

```typescript
// 不需要每个模块都定义这些类型
// 直接从 common/types 导入使用

@Get()
async findAll(): Promise<ApiResponse<User[]>> {
  // ← 类型安全，IDE 可以自动补全
  return {
    code: '0',
    message: 'Success',
    data: [...],
    timestamp: Date.now(),
    requestId: '...',
  };
}

@Get('paginated')
async getPaginated(): Promise<ApiResponse<PaginatedResponse<User>>> {
  // ← 完全类型安全的分页响应
  return {
    code: '0',
    message: 'Success',
    data: {
      items: [...],
      total: 100,
      page: 1,
      limit: 10,
      hasMore: true,
    },
    timestamp: Date.now(),
    requestId: '...',
  };
}
```

#### 为什么这样设计？

| 问题 | 传统做法 | Common 设计 |
|------|---------|-----------|
| 响应格式不统一 | 每个 endpoint 返回不同格式 | 强制统一 ApiResponse 格式 |
| TypeScript 类型检查不完整 | `any` 类型泛滥 | 完整的类型定义 |
| 前端无法确定数据结构 | 容易出错 | 清晰的数据结构定义 |
| 分页逻辑每个模块都写 | 代码重复 | 提供标准 PaginatedResponse |

---

### 6️⃣ **Constants（常量）** - 常量管理

**文件**：`common/constants/index.ts`

#### 作用
集中管理项目中的所有**常量值**，避免硬编码。

#### 定义的常量

```typescript
// HTTP 状态码常量
export const HTTP_STATUS = {
  SUCCESS: 200,
  CREATED: 201,
  BAD_REQUEST: 400,
  UNAUTHORIZED: 401,
  FORBIDDEN: 403,
  NOT_FOUND: 404,
  INTERNAL_ERROR: 500,
};

// 业务错误码常量
export const ERROR_CODES = {
  INVALID_INPUT: 'INVALID_INPUT',
  UNAUTHORIZED: 'UNAUTHORIZED',
  FORBIDDEN: 'FORBIDDEN',
  NOT_FOUND: 'NOT_FOUND',
  INTERNAL_ERROR: 'INTERNAL_ERROR',
  RATE_LIMIT_EXCEEDED: 'RATE_LIMIT_EXCEEDED',
};

// AI 模式常量
export const AI_MODES = {
  RAG: 'rag',
  AGENT: 'agent',
  MULTIAGENT: 'multiagent',
  MCP: 'mcp',
};
```

#### 使用示例

```typescript
// 传统做法 - 硬编码魔数
if (statusCode === 404) {
  throw new Error('not found');
}

// Common 设计 - 使用常量
if (statusCode === HTTP_STATUS.NOT_FOUND) {
  throw new Error(ERROR_CODES.NOT_FOUND);
}

// 自动补全支持
const code = ERROR_CODES.  // ← IDE 会列出所有可用的错误码
```

#### 为什么这样设计？

| 问题 | 传统做法 | Common 设计 |
|------|---------|-----------|
| 魔数散布在代码各处 | 难以维护和理解 | 集中定义，语义清晰 |
| 改一个常量需要全局搜索 | 容易遗漏 | 只需改一个地方 |
| 常量值容易写错 | 拼写错误导致 bug | 使用常量，IDE 自动补全 |

---

### 7️⃣ **Utils（工具）** - 通用函数

**文件**：`common/utils/index.ts`

#### 作用
提供所有模块都可能需要的**通用工具函数**。

#### 提供的工具函数

```typescript
// 生成请求 ID
export function generateRequestId(): string {
  return `REQ-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
}

// 生成任意 ID
export function generateId(prefix: string = ''): string {
  const id = `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
  return prefix ? `${prefix}-${id}` : id;
}

// 延迟函数
export function delay(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

// JSON 验证
export function isValidJSON(str: string): boolean {
  try {
    JSON.parse(str);
    return true;
  } catch {
    return false;
  }
}

// 字符串截断
export function truncateString(str: string, maxLength: number): string {
  return str.length > maxLength ? str.substring(0, maxLength) + '...' : str;
}

// 文本规范化
export function normalizeText(text: string): string {
  return text
    .trim()
    .toLowerCase()
    .replace(/\s+/g, ' ')
    .replace(/[^\w\s]/g, '');
}

// 空值检查
export function isEmpty(value: any): boolean {
  if (value === null || value === undefined) return true;
  if (typeof value === 'string') return value.trim().length === 0;
  if (Array.isArray(value)) return value.length === 0;
  if (typeof value === 'object') return Object.keys(value).length === 0;
  return false;
}
```

#### 使用示例

```typescript
import { generateId, delay, isEmpty } from '@common/utils';

// 生成唯一 ID
const userId = generateId('USER');  // USER-1700000000000-abc123

// 等待一段时间
await delay(5000);  // 等待 5 秒

// 检查是否为空
if (isEmpty(input)) {
  throw new Error('Input cannot be empty');
}
```

#### 为什么这样设计？

| 问题 | 传统做法 | Common 设计 |
|------|---------|-----------|
| 常用函数在各模块重复实现 | 代码重复 | 集中提供，直接使用 |
| 函数实现可能存在差异 | 行为不一致 | 统一实现，行为一致 |
| 工具函数难以找到 | 效率低 | 集中在 common/utils |

---

### 8️⃣ **Middleware（中间件）** - 请求前置处理

**文件**：`common/middleware/`

#### 作用
中间件在 NestJS 请求处理管道中**早于 Guard 执行**，用于**全局请求前置处理**。

#### 设计说明

```typescript
// 虽然目前为空，但预留了这个位置用于:
// 1. CORS 处理
// 2. 请求体大小限制
// 3. 请求头验证
// 4. 性能监控

@Injectable()
export class RequestMetricsMiddleware implements NestMiddleware {
  use(req: Request, res: Response, next: NextFunction) {
    const startTime = Date.now();
    
    res.on('finish', () => {
      const duration = Date.now() - startTime;
      console.log(`${req.method} ${req.url} - ${duration}ms`);
    });
    
    next();
  }
}
```

#### 为什么这样设计？

| 阶段 | 作用 | 例子 |
|------|------|------|
| Middleware | 全局请求处理 | CORS、日志 |
| Guard | 权限验证 | 认证、授权 |
| Interceptor | 业务逻辑处理 | 数据转换、日志 |
| Controller | 业务处理 | API 实现 |
| Filter | 异常处理 | 错误格式统一 |

---

### 9️⃣ **Pipes（管道）** - 数据验证和转换

**文件**：`common/pipes/`

#### 作用
管道用于**数据验证和转换**，例如 DTO 验证。

#### 使用示例

```typescript
import { ValidationPipe } from '@nestjs/common';

@Module({
  providers: [
    {
      provide: APP_PIPE,
      useClass: ValidationPipe,  // ← 自动验证 DTO
    }
  ]
})
export class AppModule {}

@Post()
async create(
  @Body() createUserDto: CreateUserDto,  // ← 自动验证
) {
  // 如果 createUserDto 不符合定义，自动返回 400
  return this.usersService.create(createUserDto);
}
```

---

## 📊 完整的请求处理流程

```
┌─────────────────────────────────────────────────────────────┐
│ 1. 请求进入 Middleware                                       │
│    - CORS 处理、日志记录、请求体大小检查                      │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. 进入 Guard 守卫                                            │
│    - AuthGuard: 检查是否认证? ✓/✗                            │
│    - RolesGuard: 检查权限? ✓/✗                               │
│    - RateLimitGuard: 检查限流? ✓/✗                           │
│    （任何失败则返回 4xx 错误）                                │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. 进入 Pipe 管道                                             │
│    - ValidationPipe: 验证 DTO ✓/✗                            │
│    （验证失败返回 400 错误）                                  │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 4. 进入 Interceptor 拦截器（前）                            │
│    - RequestIdInterceptor: 生成 requestId                    │
│    - LoggingInterceptor: 记录 "请求开始"                     │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 5. 执行 Controller 和 Service                                │
│    - 业务逻辑执行                                             │
│    - 可能抛出异常                                             │
└─────────────────────────────────────────────────────────────┘
                            ↓
            ┌───────────────┴───────────────┐
            ↓                               ↓
    正常返回响应                    异常被抛出
            ↓                               ↓
┌─────────────────────────────────────────────────────────────┐
│ 6. 进入 Interceptor 拦截器（后）                            │
│    - TransformInterceptor: 统一响应格式                      │
│    - LoggingInterceptor: 记录 "请求结束" 和耗时              │
└─────────────────────────────────────────────────────────────┘
            ↓                               ↓
      返回 200 响应                  异常进入 Filter
            ↓                               ↓
            │                    ┌─────────────────────────────┐
            │                    │ 7. Filter 异常过滤器        │
            │                    │ - 捕获异常                  │
            │                    │ - 统一格式化错误            │
            │                    │ - 返回 4xx/5xx 错误响应      │
            │                    └─────────────────────────────┘
            │                               ↓
            └───────────────┬───────────────┘
                            ↓
        返回给客户端 (响应头包含 requestId)
```

---

## 🎯 为什么这样设计？

### 1. **分离关注点 (Separation of Concerns)**

```
common/
├── guards/       → 负责权限
├── interceptors/ → 负责日志和数据转换
├── filters/      → 负责错误处理
├── decorators/   → 负责代码简化
├── types/        → 负责类型安全
├── constants/    → 负责常量管理
└── utils/        → 负责通用工具
```

每个组件只做一件事，易于维护和测试。

### 2. **代码复用**

```typescript
// 不需要在每个模块中重复这些代码:

// ❌ 传统做法 - 每个 module 都要写
// features/users/users.module.ts
// features/rag/rag.module.ts
// features/agent/agent.module.ts
// 都需要手动提供 LoggingInterceptor

// ✅ Common 设计 - 在 app.module.ts 全局注册一次
@Module({
  providers: [
    {
      provide: APP_INTERCEPTOR,
      useClass: LoggingInterceptor,  // ← 所有模块都能使用
    }
  ]
})
export class AppModule {}
```

### 3. **一致性**

```typescript
// 所有 API 响应格式统一
{
  code: '0',
  message: 'Success',
  data: {...},
  timestamp: 1700000000000,
  requestId: 'REQ-...'
}

// 所有错误响应格式统一
{
  code: 'INVALID_INPUT',
  message: 'Invalid email format',
  timestamp: 1700000000000,
  path: '/api/users'
}
```

### 4. **可观测性 (Observability)**

```
每个请求都有唯一的 requestId，可以追踪:
- 请求进入的时间
- 请求处理的时间
- 请求是否成功或失败
- 如果失败，是在哪个环节失败的

日志示例:
[REQ-1700000000000-abc123] GET /api/users - 开始
[REQ-1700000000000-abc123] 查询数据库 - 50ms
[REQ-1700000000000-abc123] 格式化响应 - 10ms
[REQ-1700000000000-abc123] GET /api/users - 结束 (总耗时 60ms)
```

### 5. **安全性**

```typescript
// Guards 确保:
@UseGuards(AuthGuard)  // ← 必须是认证用户
@UseGuards(RolesGuard) // ← 必须是 admin 角色
@UseGuards(RateLimitGuard)  // ← 防止 API 滥用

// 可以组合使用:
@UseGuards(AuthGuard, RolesGuard, RateLimitGuard)
delete(@Param('id') id: string) { }
```

### 6. **可维护性**

```typescript
// 修改日志格式？只需改一个地方:
// common/interceptors/index.ts

// 修改错误响应格式？只需改一个地方:
// common/filters/index.ts

// 添加新的业务常量？只需改一个地方:
// common/constants/index.ts

// 不需要在 10+ 个 controller 中改代码
```

---

## 🚀 实际应用案例

### 场景：添加新的 API 端点

**传统做法 - 重复代码**：
```typescript
@Post('/users')
@UseGuards(AuthGuard, RateLimitGuard)
@UseInterceptors(LoggingInterceptor)
async createUser(@Body() dto: CreateUserDto, @Req() req: Request) {
  try {
    const requestId = req.headers['x-request-id'];
    console.log(`[${requestId}] Creating user...`);
    
    const user = await this.usersService.create(dto);
    
    console.log(`[${requestId}] User created successfully`);
    
    return {
      code: '0',
      message: 'Success',
      data: user,
      timestamp: Date.now(),
      requestId,
    };
  } catch (error) {
    console.error(`[${requestId}] Error:`, error);
    
    return {
      code: 'ERROR',
      message: error.message,
      timestamp: Date.now(),
    };
  }
}
```

**Common 设计 - 简洁清晰**：
```typescript
@Post('/users')
async createUser(@Body() dto: CreateUserDto) {
  // ✅ Guards 和 Interceptors 自动处理
  // ✅ requestId 自动生成和日志记录
  // ✅ 响应自动格式化
  // ✅ 异常自动被 Filter 处理
  
  return await this.usersService.create(dto);
}
```

**节省了 80% 的代码！**

---

## 📈 扩展流程

当你要添加新功能时：

1. **简单功能** → 直接在 `features/` 创建模块，自动继承 `common/` 的所有功能
2. **需要新的 Guard** → 在 `common/guards/` 中添加，所有模块都能使用
3. **需要新的拦截器** → 在 `common/interceptors/` 中添加，全局应用
4. **需要新的工具函数** → 在 `common/utils/` 中添加，所有模块都能导入

一切都是标准化、可复用、易维护的！

---

## 总结表

| 组件 | 职责 | 执行时机 | 用途 |
|------|------|---------|------|
| **Middleware** | 全局前置处理 | 最早 | CORS、日志、性能监控 |
| **Guard** | 权限验证 | 早期 | 认证、授权、限流 |
| **Pipe** | 数据验证和转换 | 中期 | DTO 验证 |
| **Interceptor** | 业务逻辑处理 | 中后期 | 日志、数据转换、性能监控 |
| **Controller** | 业务处理 | 主体 | API 实现 |
| **Filter** | 异常处理 | 最后 | 错误格式统一 |
| **Decorator** | 代码简化 | 注入时 | 代码重用和简化 |
| **Types** | 类型安全 | 编译时 | TypeScript 类型检查 |
| **Constants** | 常量管理 | 运行时 | 避免硬编码 |
| **Utils** | 工具函数 | 按需 | 通用工具函数库 |

---

希望这个详细的设计说明能帮助你理解 `common` 模块的设计理念！
