# Application PostgreSQL Persistence Requirements

Date activated: 2026-07-27.

## Goal

Make PostgreSQL the authoritative store for an application and its complete
workflow. Browser storage may cache data but must not be required to restore an
application after restart, browser reset, or use on another device.

## Required Data

- Visa case ownership, title, route, stage, status and canonical facts.
- Complete current `CaseWorkflow`, including fields, steps, materials,
  proposals, version summaries and activities.
- Immutable workflow snapshot for every synchronized formal version.
- Uploaded material metadata and generated export metadata.
- Existing physical material/export bytes remain in private file storage.

## Required Behaviour

- Use TypeORM migrations with `synchronize: false`.
- Require `DATABASE_URL` and fail startup clearly when unavailable.
- Import existing JSON case/material/export metadata without overwriting newer
  database records.
- Return the stored full workflow through the existing cases API.
- Save the full workflow on create and update.
- Restore a selected application from the BFF rather than depending on
  LocalStorage.
- Keep recoverable archive status.
- Expose explicit permanent deletion with owner verification and confirmation.
- Permanent deletion must remove physical files and database rows for the case,
  workflow versions, materials and exports.

## Verification

- Migration runs against PostgreSQL from an empty schema.
- BFF build and focused/full Jest suites pass.
- Frontend build passes.
- Browser flow creates, edits, reloads, switches and restores an application.
- Permanent deletion leaves no case, workflow-version, file/export metadata or
  physical case directory.
