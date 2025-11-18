# Memora

Memora 是一个采用 monorepo 模式管理的现代化全栈应用，后端基于 NestJS，前端基于 React + Vite 构建。通过 pnpm workspace 统一管理多应用与共享包。


## 项目结构

```
Memora/
├── apps/
│   ├── backend/          # NestJS 后端应用
│   └── frontend/         # React + Vite 前端应用
├── packages/
│   └── utils/           # 工具函数库
├── package.json         # 根工作区配置
└── pnpm-workspace.yaml  # pnpm 工作区配置
```

## 安装

1. 克隆项目：
```bash
git clone <repository-url>
cd Memora
```

2. 安装依赖：
```bash
pnpm install
pnpm build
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

## 许可证

UNLICENSED
