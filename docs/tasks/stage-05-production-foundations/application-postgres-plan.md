# Application PostgreSQL Persistence Plan

## Workstream 1: Database Foundation

- Configure TypeORM from `DATABASE_URL`.
- Add PostgreSQL entities and migration.
- Add migration scripts and disable schema synchronization.

## Workstream 2: Repositories and Legacy Import

- Add repository classes for cases, workflow versions and artifacts.
- Import existing `cases.json` and `metadata.json` records idempotently.
- Preserve existing stored file paths.

## Workstream 3: BFF Contracts

- Convert case operations and owner checks to async repository access.
- Add complete workflow to create/update/read contracts.
- Add permanent delete endpoint and artifact purge.
- Propagate async behaviour through chat and conversation paths.

## Workstream 4: Frontend Authority

- Send complete workflow on every synchronization.
- Restore server workflow before consulting browser cache.
- Change delete confirmation to explicit permanent deletion.
- Keep LocalStorage only as an offline/startup cache.

## Verification

```powershell
pnpm --filter ./apps/backend-bff build
pnpm --filter ./apps/backend-bff test -- --runInBand
pnpm --filter ./apps/frontend build
```

Run the migration and browser persistence/deletion acceptance against the local
PostgreSQL database without running a competing Nest build watcher.

## Completion

- [x] PostgreSQL entities, repositories and migration.
- [x] Idempotent legacy JSON metadata import.
- [x] Full workflow create/update/read contract.
- [x] Frontend server-authoritative restore and debounced autosave.
- [x] Permanent case and physical artifact deletion.
- [x] Migration, restart persistence smoke test, backend tests and both builds.
