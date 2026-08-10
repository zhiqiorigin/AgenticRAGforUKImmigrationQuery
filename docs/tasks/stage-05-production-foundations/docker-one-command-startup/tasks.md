# Stage 05 One-Command Docker Startup Tasks

Overall task: provide one reliable Docker Compose command for local
production-style startup and testing.

## Current Baseline

- [x] Inspect the existing Compose file, Dockerfiles, environment templates,
  and README startup paths.
- [x] Record the deployment simplification slice in the task index.
- [x] Create kickoff documentation.

## Compose and Build

- [x] Start core application services from the default Compose command.
- [x] Build the BFF-served frontend with a same-origin `/api` base URL.
- [x] Include the tracked pnpm lockfile in Docker build contexts.
- [x] Preserve pnpm workspace dependency symlinks in the BFF runtime image.
- [x] Declare the BFF's direct Express runtime dependency.

## Documentation

- [x] Make the one-command workflow the primary Docker path in both READMEs.

## Verification Gates

- [ ] Resolved Compose configuration is valid.
- [ ] Combined BFF/frontend production image builds successfully.
- [ ] A configured local environment starts and its health checks pass.
