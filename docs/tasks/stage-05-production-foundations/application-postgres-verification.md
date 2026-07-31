# Application PostgreSQL Persistence Verification

Date verified: 2026-07-27.

## Result

The application workflow is now stored authoritatively in PostgreSQL. The
browser keeps a cache for startup resilience, but case create, edit, switch,
restore, version snapshot, material metadata, export metadata and permanent
deletion use the BFF persistence layer.

## Database Verification

- Migration `CreateApplicationPersistence1785189000000` ran successfully
  against the local `memora_db`.
- Tables created:
  - `visa_cases`
  - `application_workflow_versions`
  - `application_material_files`
  - `application_exports`
- A real case with workflow version 3 was created through `POST /api/cases`.
- The BFF process was stopped and started again.
- `GET /api/cases/:id` restored the same title and workflow version.
- `DELETE /api/cases/:id` permanently deleted the smoke-test case.

## Automated Verification

```text
Backend build: passed
Backend Jest: 18 suites, 53 tests passed
Frontend build: passed
```

The frontend build retains the existing Vite large-chunk advisory; it is not a
failure and is unrelated to persistence.

## Residual Risk

Database deletion and filesystem deletion cannot be one atomic transaction.
The implementation removes physical files first and only then deletes the
database case. A future production storage adapter should add a durable cleanup
job or outbox for recovery from process failure between those operations.
