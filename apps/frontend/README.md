# UKImmigrationCompass Frontend

React + Vite frontend for UKImmigrationCompass.

## Structure

```text
src/
|-- api/                    # BFF API clients
|-- components/             # Shared presentational components
|-- features/               # Feature modules
|   `-- visa-assistant/
|       |-- components/     # Feature-specific UI and workbench views
|       `-- constants.ts
|-- routes/                 # Route-level screens
|-- store/                  # Feature state hooks
|-- types/                  # Shared API/domain types
|-- App.tsx
|-- App.css
|-- index.css
`-- main.tsx
```

## Architecture

The app uses a lightweight, library-free architecture:

- `api/` owns network calls to the NestJS BFF.
- `types/` defines backend response shapes and UI view types.
- `store/` owns stateful hooks, active workspace state, and feature actions.
- `routes/` composes the page-level shell.
- `features/` owns domain-specific UI components and workbench screens.
- `components/` contains shared low-level UI pieces.

This keeps the project ready for React Router, TanStack Query, Zustand, or a design system later without forcing those dependencies now.

## Environment

```env
VITE_BFF_URL=/api
# Optional override; telemetry is disabled during local development and enabled
# in production unless explicitly set to false.
VITE_TELEMETRY_ENABLED=false
```

If unset, the app uses `/api`. Vite proxies this path to the local BFF during
development, while production serves both the UI and BFF from the same origin.
This avoids browser CORS preflight requests.

When enabled, telemetry is buffered in `sessionStorage` and sent only when a
batch reaches 50 events or approximately 10 KB, with a final best-effort send
when the page exits. The BFF stores each accepted batch.

To collect telemetry locally, explicitly set:

```env
VITE_TELEMETRY_ENABLED=true
```

## Commands

```bash
pnpm dev
pnpm lint
pnpm build
```

## Current Workbench

`VisaAssistantRoute` now presents a multi-section assistant workspace:

- `Overview`: case snapshot, command cards, next actions, activity metrics.
- `Assistant`: policy-grounded chat, sample questions, and citations.
- `Materials`: document preparation planner for the content generation agent.
- `Policy`: policy namespace/library overview for retrieval scope.
- `Review`: reliability checks for the evaluation agent.
- `Operations`: BFF traffic and route latency monitoring.

The right-hand evidence desk remains visible across views so the latest agent state, verification status, and citations are always inspectable.
