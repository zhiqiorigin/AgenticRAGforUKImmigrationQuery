# Route-Level Code Splitting

## Status

Implementation and production build verification complete on the existing
`codex/stage-05-application-optimization` branch. Browser navigation QA and
post-deployment FCP/LCP measurement remain.

## Objective

Reduce initial JavaScript required for public and workspace first paint by
loading route components only when the user navigates to their route.

## Scope

- Convert static page imports in `apps/frontend/src/routes/router.tsx` to React
  Router lazy route modules.
- Preserve public/workspace layout shells, redirects, error boundaries, and
  current route URLs.
- Verify the frontend TypeScript production build and inspect emitted chunks.

## Result

The production build now emits separate chunks for public routes such as
Landing, Services, Login, Register, Evaluation, Cases, and About. Workspace
feature routes are also lazy modules. The largest emitted JavaScript warning
chunk fell from approximately 880 kB before this slice to approximately 550 kB
after route splitting; it remains a follow-up candidate for dependency-level
splitting.

## Out Of Scope

- Migrating the Vite SPA to SSR/SSG.
- Changing route data contracts or user flows.
- Redesigning individual screens.
