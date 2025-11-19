# 后端项目架构

## 📁 目录结构

```
src/
├── common/                     # 通用模块 (跨项目共享)
│   ├── constants/             # 常量定义
│   ├── types/                 # 通用类型
│   ├── utils/                 # 工具函数
│   ├── guards/                # 守卫 (认证、授权、速率限制等)
│   ├── interceptors/          # 拦截器 (日志、响应转换等)
│   ├── filters/               # 异常过滤器
│   ├── decorators/            # 自定义装饰器
│   ├── middleware/            # 中间件
│   └── pipes/                 # 数据管道
│
├── features/                  # 功能模块 (业务逻辑)
│   ├── rag/                   # RAG 功能
│   │   ├── rag.controller.ts
│   │   ├── rag.service.ts
│   │   └── rag.module.ts
│   ├── agent/                 # Agent 功能
│   ├── multiagent/            # MultiAgent 功能
│   ├── mcp/                   # MCP 功能
│   └── types.ts               # AI 相关类型定义
│
├── app.module.ts              # 应用主模块
├── app.controller.ts          # 应用主控制器
├── app.service.ts             # 应用主服务
└── main.ts                    # 应用入口
```

## 🏗️ 架构设计原则

### 1. **分层设计**
- **common/** - 通用基础设施层，所有模块都可使用
- **features/** - 功能业务层，实现具体业务逻辑

### 2. **关注点分离**
- **Guard** - 权限和访问控制
- **Interceptor** - 请求/响应处理
- **Filter** - 异常处理
- **Decorator** - 元数据和简化代码
- **Service** - 业务逻辑
- **Controller** - 路由和请求处理

### 3. **可扩展性**
- 每个功能模块独立，易于扩展
- 通用工具集中管理，提高复用性
- 插件化设计，支持新功能快速集成

## 📦 通用模块使用指南

### Guards (守卫)
```typescript
import { AuthGuard, RolesGuard, RateLimitGuard } from '@common/guards';

@Controller('api/feature')
@UseGuards(AuthGuard, RateLimitGuard)
export class FeatureController {}
```

### Interceptors (拦截器)
```typescript
import { LoggingInterceptor } from '@common/interceptors';

@UseInterceptors(LoggingInterceptor)
export class FeatureController {}
```

### Decorators (装饰器)
```typescript
import { RequestId, CurrentUser, IpAddress } from '@common/decorators';

@Get()
getInfo(
  @RequestId() requestId: string,
  @CurrentUser() user: any,
  @IpAddress() ip: string,
) {}
```

### Utils (工具函数)
```typescript
import { generateRequestId, delay, isEmpty } from '@common/utils';

const id = generateRequestId();
await delay(1000);
if (isEmpty(value)) { }
```

## 🚀 添加新功能模块

1. 在 `features/` 下创建新目录
2. 创建 `*.service.ts` 实现业务逻辑
3. 创建 `*.controller.ts` 定义路由
4. 创建 `*.module.ts` 组织模块
5. 在 `app.module.ts` 导入新模块

## 🔄 功能迭代计划

- [ ] RAG 完整实现
- [ ] Agent 框架集成
- [ ] MultiAgent 协调
- [ ] MCP 协议集成
- [ ] 数据库支持
- [ ] 缓存层支持
- [ ] 认证授权系统
