# Memora

一个现代化的全栈应用，使用 NestJS 后端和 React 前端构建。

## 项目结构

```
Memora/
├── apps/
│   ├── backend/          # NestJS 后端应用
│   └── frontend/         # React + Vite 前端应用
├── packages/
│   ├── ai-sdk/          # AI SDK 包
│   ├── shared-types/    # 共享类型定义
│   └── utils/           # 工具函数库
├── package.json         # 根工作区配置
└── pnpm-workspace.yaml  # pnpm 工作区配置
```

## 技术栈

### 后端
- **NestJS** - 企业级 Node.js 框架
- **TypeScript** - 类型安全的 JavaScript
- **Jest** - 单元测试框架

### 前端
- **React 19** - UI 库
- **TypeScript** - 类型安全
- **Vite** - 下一代前端构建工具
- **ESLint** - 代码检查

### 包管理
- **pnpm** (v10.0.0) - 快速、节省磁盘空间的包管理器
- **Monorepo** 工作区管理

## 环境要求

- Node.js >= 18.0.0
- pnpm >= 10.0.0

## 安装

1. 克隆项目：
```bash
git clone <repository-url>
cd Memora
```

2. 安装依赖：
```bash
pnpm install
```

## 开发

### 同时启动前端和后端
```bash
pnpm dev
```

前端运行在 `http://localhost:5173`  
后端运行在 `http://localhost:3000`

### 单独启动

启动后端开发服务器：
```bash
pnpm dev:backend
```

启动前端开发服务器：
```bash
pnpm dev:frontend
```

## 构建

构建所有项目：
```bash
pnpm build
```

## 脚本命令

| 命令 | 说明 |
|------|------|
| `pnpm dev` | 同时启动前端和后端（开发模式） |
| `pnpm dev:backend` | 启动后端开发服务器 |
| `pnpm dev:frontend` | 启动前端开发服务器 |
| `pnpm build` | 构建所有项目 |
| `pnpm lint` | 检查所有项目代码风格 |
| `pnpm build:link` | 重新安装所有依赖 |

## 后端开发

### 项目结构
```
apps/backend/
├── src/
│   ├── app.controller.ts   # 主控制器
│   ├── app.service.ts      # 主服务
│   ├── app.module.ts       # 主模块
│   └── main.ts             # 应用入口
├── test/                   # E2E 测试
└── package.json
```

### 后端脚本
- `npm run start` - 生产模式启动
- `npm run start:dev` - 开发模式启动（监听文件变化）
- `npm run start:debug` - 调试模式启动
- `npm run build` - 构建项目
- `npm run lint` - 检查代码
- `npm run test` - 运行单元测试
- `npm run test:e2e` - 运行 E2E 测试

## 前端开发

### 项目结构
```
apps/frontend/
├── src/
│   ├── App.tsx            # 主组件
│   ├── main.tsx           # 应用入口
│   ├── index.css          # 全局样式
│   └── assets/            # 静态资源
├── public/                # 公开资源
├── vite.config.ts         # Vite 配置
└── package.json
```

### 前端脚本
- `pnpm dev` - 启动开发服务器
- `pnpm build` - 构建项目
- `pnpm preview` - 预览构建结果
- `pnpm lint` - 检查代码

## 许可证

UNLICENSED
