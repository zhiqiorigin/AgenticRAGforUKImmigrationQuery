# Stage 05: One-Command Docker Startup

Date: 2026-08-09

## Stage Goal

Make local production-style testing predictable: after a one-time `.env`
setup, one Docker Compose command builds and starts the UI, BFF, Python service,
database, and observability services.

## Current Status

Status: active.

## Branch

`codex/stage-05-application-optimization` (reused because the worktree already
contains unrelated in-progress changes).

## Current Progress

- Dockerfiles exist for the Python backend, standalone frontend, and combined
  BFF + SSR frontend image.
- Compose includes health checks and service dependencies.
- The BFF is the intended production browser entry point.

## Main Gaps

- The application services were hidden behind a `full` profile, so the most
  obvious Compose command started infrastructure only.
- The Docker ignore file excluded the tracked pnpm lockfile even though both
  TypeScript Dockerfiles require it for deterministic installation.
- The BFF runtime image flattened pnpm workspace symlinks, making NestJS
  packages unavailable at runtime.
- The BFF directly imports Express without declaring it as a production
  dependency, which local hoisting had masked.
- The combined production frontend build defaulted to a localhost API origin,
  which is invalid for remote browser users.
- Documentation presented multiple competing startup paths without a primary
  end-to-end command.

## Deliverables

- Default Compose command starts the complete production-style stack.
- BFF-built frontend uses `/api` on the same browser origin.
- Docker build contexts include the lockfile required by `pnpm install
  --frozen-lockfile`.
- The BFF runtime preserves pnpm's workspace paths so Node can resolve its
  production dependencies.
- Direct BFF runtime imports are declared in the BFF package manifest.
- The preserved pnpm store is linked at the BFF package boundary for Express.
- English and Chinese README files document the one-command workflow.

## Verification

- Validate resolved Compose configuration.
- Build the combined BFF image and verify frontend and BFF builds.
- Start the stack manually with `docker compose up -d --build` when valid model
  credentials are configured.
