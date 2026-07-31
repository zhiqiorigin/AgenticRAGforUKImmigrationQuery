# Application Frontend Component Refactor

Date: 2026-07-27

## Goal

Refactor the current application screen into explicit, testable components
that match the user workflow documented in
`docs/project/application-user-operation-flow.zh-CN.md`.

## Scope

The first implementation slice affects `apps/frontend` only:

- keep `ApplicationView` as the route-level container;
- extract the create-application wizard;
- extract the schema-driven flow/store adapter;
- extract the page header and tabs;
- extract proposal and history panels;
- extract the export dialog and JSON export builder;
- preserve the existing `ApplicationFlowRenderer`, JSON templates, Zustand
  actions, route behavior, copy, and CSS class names.

## Current State

- `ApplicationView.tsx` owns application creation, guided flow composition,
  legacy steps/materials, proposal review, history, header, tabs, and export.
- The schema-driven flow is already decomposed under
  `src/components/application-flow`.
- `useApplicationStore` remains the browser-side workflow fact source and only
  synchronizes a compact case summary to the BFF.
- Material selection records file names only; no user-file upload API exists.
- The worktree contains existing uncommitted frontend, BFF, Python, and
  documentation changes. This slice must not revert or rewrite unrelated work.

## Component Boundaries

```text
ApplicationView
├── ApplicationPageHeader
├── ApplicationTabs
├── ApplicationFlowTab
├── ApplicationProposalsPanel
├── ApplicationHistoryPanel
└── ApplicationExportDialog
```

Presentation components receive typed props and do not read Zustand directly.
The route container owns navigation and dialog state. Domain mutations remain
in the existing store until a full server-side Workflow contract is available.

## Out of Scope

- PostgreSQL workflow persistence;
- production authentication;
- real material binary upload;
- service-authoritative readiness validation;
- PDF or Word generation;
- direct UKVI submission.

## Verification

```powershell
pnpm --filter ./apps/frontend build
```

Manual browser QA should confirm:

- the three application tabs still navigate correctly;
- Ask AI and Export still work;
- proposals and version history render unchanged;
- the export dialog closes by button and backdrop;
- desktop and mobile layout preserve existing CSS behavior.

## Verification Record

Completed on 2026-07-27:

- `pnpm --filter ./apps/frontend build` passed;
- application page loaded at `/workspace/application`;
- version history and proposal tabs rendered after navigation;
- export dialog opened and closed with Escape;
- no browser console errors were observed.

The first baseline build attempt ended when the Vite esbuild service exited
while transforming the pre-existing material uploader. A clean rerun passed
with 510 transformed modules, so this was treated as a transient build-process
failure rather than a TypeScript or component regression.

## Follow-Up Risks

- `ApplicationView` still contains legacy steps and materials panels that are
  not part of the current visible tab set.
- Workflow data is still browser-authoritative and only a compact case summary
  reaches the BFF.
- Material selection still records file names only.
- A focused ESLint command could not run because the workspace did not expose
  an `eslint` executable to `pnpm exec`; the production build remains the
  completed frontend verification gate.
