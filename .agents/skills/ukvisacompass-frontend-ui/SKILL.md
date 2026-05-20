---
name: ukvisacompass-frontend-ui
description: Use for UKVisaCompass frontend work involving Vite, React 19, TypeScript, Tailwind CSS 4, Zustand, React Router, chat UI, public pages, workspace screens, markdown rendering, citations display, reliability UI, accessibility, or visual QA under apps/frontend.
---

# UKVisaCompass Frontend UI

Use this skill when changing frontend screens, layout, routing, state, chat
flows, Markdown rendering, citation display, or visual behavior.

## Workflow

1. Read `AGENTS.md`.
2. Inspect existing components, routes, stores, styles, and API clients.
3. Keep the UI task-oriented: answers, evidence, citations, reliability, case
   context, and next actions matter most.
4. Prefer existing components and styling conventions.
5. For complex UI, use explicit variants and composition instead of many boolean
   mode props.
6. Run frontend build after meaningful changes.

## Core Rules

- Build product screens, not marketing pages, unless requested.
- Sanitize or constrain model-generated Markdown/HTML.
- Preserve citation and reliability display paths.
- Avoid layout shifts and text overflow on desktop and mobile.
- Do not introduce new state libraries or UI frameworks without clear need.
- Keep frontend calls behind the BFF or existing API surface.

## References

Read only what is relevant:

- `references/ui-checklist.md` for UI implementation and review.
- `references/chat-ui.md` for assistant-specific interaction rules.

