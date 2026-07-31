# Application PostgreSQL Persistence Analysis

## Current State

- `CasesService` uses an in-memory map mirrored to `cases.json`.
- `ApplicationFilesService` stores file/export metadata in `metadata.json`.
- File bytes are stored below `APPLICATION_STORAGE_DIR`.
- The BFF has TypeORM and `pg` dependencies but no configured data source,
  entities or migrations.
- The complete `CaseWorkflow` is stored in Zustand LocalStorage; the BFF only
  receives compact canonical facts.
- The current UI delete operation only patches `status=archived`.

## Risks

- Replacing synchronous map access with PostgreSQL requires async propagation
  through cases, chat preparation, conversation case validation and file owner
  checks.
- Filesystem deletion and database deletion cannot share one ACID transaction;
  physical cleanup must complete before the final database case deletion, with
  idempotent retry behaviour.
- Existing JSON records and file bytes must remain addressable after migration.
- A running Nest watch process and a separate build both write `dist`; avoid
  concurrent verification against the user's development watcher.

## Decision

- PostgreSQL stores all application and artifact metadata.
- `visa_cases.workflow` stores the current complete workflow as JSONB.
- `application_workflow_versions` stores one JSONB snapshot per case/version.
- Material/export tables use foreign keys with `ON DELETE CASCADE`.
- Physical files remain under the configured private storage root for this
  stage; object storage is a later adapter.
