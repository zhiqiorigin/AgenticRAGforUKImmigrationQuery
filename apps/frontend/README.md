# UK Visa Helper Frontend

React + Vite frontend for the UK Visa Helper assistant.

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
VITE_BFF_URL=http://localhost:3001/api
```

If unset, the app uses:

```text
http://localhost:3001/api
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
