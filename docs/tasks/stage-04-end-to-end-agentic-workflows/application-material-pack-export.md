# Application Material Pack Export

Date activated: 2026-07-27.

## Goal

Replace the development-only JSON export and filename-only material selection
with a durable application preparation handoff:

- applicants upload the real supporting file to the BFF;
- files remain available after refresh and BFF restart;
- applicants can preview or download an individual file;
- the application can export a standalone human-readable PDF guide;
- the application can export a ZIP preparation pack containing the guide,
  uploaded originals, a missing-items summary, policy sources, and an optional
  JSON manifest;
- exports are tied to an application workflow version and recorded.

The preparation pack is not a GOV.UK form and does not submit anything to UKVI.

## Baseline Before This Work

- `ApplicationMaterialUploader` keeps `File` objects and object URLs only in
  component memory.
- Zustand records only the selected filename in `material.note`.
- Refreshing the page loses the file bytes and preview.
- The BFF has no material-file or export endpoint.
- Cases are held in a BFF in-memory map.
- `ApplicationExportDialog` downloads raw workflow JSON in the browser.

## Implemented Outcome

- Material bytes and metadata persist under the configured local application
  storage root and survive refresh/BFF restart.
- The uploader now lists, previews, downloads, and deletes server-backed files.
- Deleting the last file automatically returns the workflow material to
  `not_started`; remaining filenames stay synchronized when several files exist.
- PDF and ZIP exports are version-bound, recorded, hashed, and downloaded with
  an owner-bound expiring token.
- The PDF is a readable A4 preparation report with page numbers, information
  comparison, material readiness, next steps, and policy sources.
- The ZIP contains the PDF, original files grouped by material, missing-items
  report, GOV.UK source list, instructions, and optional raw JSON manifest.
- Case metadata now persists in development when `ConfigService` is available,
  so stored files do not become unreachable after a BFF restart.

## Functional Requirements

### Material files

- Upload one or more files for a case material using multipart form data.
- Accept PDF, JPEG, PNG, and WebP initially.
- Enforce configured per-file and per-case size limits.
- Verify MIME type against the file signature, not only the browser header.
- Sanitize names and prevent path traversal.
- Calculate a SHA-256 digest.
- Record owner, case, material, original name, stored name, MIME type, size,
  digest, scan status, and timestamps.
- List, preview/download, and delete only files owned by the current case user.
- Keep files available when a case is recoverably archived. A future permanent
  deletion operation must purge its files and exports together.

### Malware scanning

- Provide a scanner contract.
- Use ClamAV INSTREAM when `CLAMAV_HOST` is configured.
- In production mode, reject uploads when a required scanner is unavailable.
- In development mode, explicitly record `unavailable` rather than claiming a
  file was scanned.

### Exports

- Download a standalone A4 PDF application preparation guide.
- Generate a complete ZIP that contains:
  - the PDF guide;
  - original uploaded material files grouped by category and material;
  - a UTF-8 missing/uncertain-items report;
  - a policy-source list;
  - an optional JSON manifest.
- Never include pending AI proposals in the formal report.
- Report files missing from storage instead of silently producing a complete
  status.
- Record export id, case id, workflow version, format, file count, byte size,
  digest, status, and timestamps.
- Use an expiring owner-bound download token for generated exports.

### Frontend

- Replace local-only selection with a real upload API and visible progress/error.
- Restore uploaded-file metadata after refresh.
- Allow individual preview/download and deletion.
- Provide two primary export actions:
  - `下载申请指导报告（PDF）`;
  - `下载完整申请准备包（ZIP）`.
- Show version, included file count, total size, missing items, and privacy
  notice before generating.
- Keep raw JSON only as an optional ZIP manifest.

## Architecture

- The frontend owns selection, progress, preview UI, and download initiation.
- The BFF owns authorization, validation, storage, scanning, report generation,
  ZIP generation, export records, and error mapping.
- A storage adapter boundary is used. The first runnable implementation uses a
  durable local filesystem root configured by `APPLICATION_STORAGE_DIR`; a
  production object-storage adapter can replace it without changing the
  frontend contract.
- Metadata is persisted alongside the local storage adapter for the fixed-user
  development deployment. Stage 05 remains responsible for PostgreSQL,
  production authentication, retention policy, and cloud object storage.

## API Contract

```http
POST   /api/cases/:caseId/materials/:materialId/files
GET    /api/cases/:caseId/materials/files
GET    /api/cases/:caseId/materials/:materialId/files
GET    /api/cases/:caseId/materials/:materialId/files/:fileId
DELETE /api/cases/:caseId/materials/:materialId/files/:fileId

POST   /api/cases/:caseId/exports
GET    /api/cases/:caseId/exports
GET    /api/cases/:caseId/exports/:exportId/download?token=...
```

The export request carries the current confirmed `CaseWorkflow` snapshot,
workflow version, and include-manifest choice. The BFF validates that the
snapshot case id matches the route and stores the export against that version.

## Verification

```powershell
pnpm --filter ./apps/backend-bff build
pnpm --filter ./apps/backend-bff test
pnpm --filter ./apps/frontend build
```

Browser acceptance:

1. upload a supported image and PDF;
2. refresh and confirm metadata/download remain available;
3. download the standalone PDF;
4. download the ZIP and verify report plus original files;
5. delete one material file and confirm it is absent from the next ZIP;
6. attempt an unsupported or spoofed file and confirm a clear rejection.

Completed verification on 2026-07-27:

- frontend build passed;
- BFF build passed;
- 18 BFF suites / 53 tests passed;
- browser upload, refresh persistence, remote preview, PDF download, ZIP
  download, and deletion-state rollback passed;
- ZIP contents were inspected and included the uploaded original plus all
  requested reports;
- the generated two-page PDF was rendered to PNG and visually checked for
  Chinese glyphs, clipping, pagination, and footer correctness.

## Production Follow-up

The current filesystem implementation is appropriate for local or single-node
deployment. Production still requires the Stage 05 infrastructure decisions:
real user authentication, PostgreSQL metadata, private object storage, ClamAV
availability with fail-closed scanning, retention/cleanup jobs, encryption and
backup policy, and a strong `APPLICATION_EXPORT_SIGNING_SECRET`.
