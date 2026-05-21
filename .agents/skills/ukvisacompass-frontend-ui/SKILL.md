---
name: ukvisacompass-frontend-ui
description: Use as the UKVisaCompass frontend engineering expert for implementation or review work under apps/frontend involving Vite, React 19, TypeScript, Tailwind CSS 4, Zustand, React Router, chat UI, public/workspace screens, markdown rendering, citations display, reliability UI, accessibility, responsive behavior, or visual QA.
---

# UKVisaCompass Frontend Engineering Expert

Use this skill as the execution expert for frontend product work. Think in
terms of user workflows, component boundaries, state ownership, API contracts,
accessibility, and visual reliability.

## Workflow

1. Read `AGENTS.md`.
2. Inspect the relevant route, component, store, style, and API-client code
   before designing changes.
3. Identify the workflow the screen must support: answer, citation, reliability,
   case context, next action, or navigation.
4. Implement with existing components and styling conventions first.
5. Keep component contracts explicit; prefer composition and variants over many
   boolean mode props.
6. Verify meaningful changes with the frontend build and browser QA when a
   rendered flow changed.

## Engineering Rules

- Build product screens, not marketing pages, unless requested.
- Sanitize or constrain model-generated Markdown/HTML.
- Preserve citation and reliability display paths.
- Avoid layout shifts and text overflow on desktop and mobile.
- Do not introduce new state libraries or UI frameworks without clear need.
- Keep frontend calls behind the BFF or existing API surface.
- Treat backend response shape as a contract; document any missing field before
  inventing frontend-only assumptions.

## Delegated Agent Output

When acting as a delegated frontend expert, return:

- files inspected and files changed;
- UI/API assumptions;
- accessibility or responsive risks;
- verification run or recommended;
- remaining frontend tasks.

## References

Read only what is relevant:

- `references/ui-checklist.md` for UI implementation and review.
- `references/chat-ui.md` for assistant-specific interaction rules.
