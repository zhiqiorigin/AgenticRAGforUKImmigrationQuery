# Legacy Backend Cleanup 记录

用户要求删除旧架构后，已完成一次受控清理。

## 已删除

- `apps/backend-bff/src/bff`
- `apps/backend-bff/src/core`
- `apps/backend-bff/src/features`

删除前已完成：

- 将唯一仍由 `BffModule` 挂载的 `import-runs` 迁移到 `apps/backend-bff/src/import-runs`。
- 从 `AppModule` 移除 `BffModule`。
- 确认 `src/bff`、`src/core`、`src/features` 不再被 `AppModule` 或目标模块引用。

## 迁移后保留的目标模块

当前 `apps/backend-bff/src` 只保留 Stage 03 目标结构和 common/bootstrap 文件：

- `chat`
- `python`
- `conversations`
- `monitoring`
- `health`
- `policy`
- `import-runs`
- `common`

## 验证

- 旧路径引用扫描通过：没有发现 `BffModule`、`./bff`、`./core`、`./features` 依赖。
- `pnpm --filter ./apps/backend-bff build` 通过。
- `pnpm --filter ./apps/backend-bff test` 通过。
