# Stage 01: Frontend Foundation

Date: 2026-05-20

## Stage Goal

Complete the frontend foundation interface before backend rebuild work begins.
This stage establishes the public visual direction, workspace shell, assistant
chat layout, responsive navigation, and core UI behavior.

## Stage Status

Status: completed baseline.

The stage is ready to upload as a frontend checkpoint. It is not yet
production-complete because backend integration, real chat responses, citations,
streaming, and browser QA still need to be completed in later stages.

## Completed Areas

### Public-facing frontend direction

- Public pages and design references are present under `docs/frontend/design`.
- The frontend visual system now uses the project blue, white, light-blue, and
  navy direction.

### Workspace shell

- Desktop workspace shell with fixed left sidebar.
- Sidebar includes brand, section navigation, icons, active states, account
  block, and refined scrollbars.
- Mobile workspace shell uses a top bar and left-side drawer navigation.

### Assistant workspace

- Assistant page uses a desktop main chat area plus right-side summary rail.
- Right-side summary rail contains visa status and recent conversations.
- Mobile assistant summary rail opens as a right-side drawer.
- Workspace canvas background is white to match the current product direction.

### Chat experience

- Chat composer follows a ChatGPT-like structure with project styling.
- Composer supports compact one-line input and expanded multiline state.
- Left plus button is CSS-drawn for accurate centering.
- Removed unused search policy and voice controls.
- Message display is lighter and closer to a conversational flow:
  user messages are right-aligned blue bubbles, assistant messages are lighter
  content blocks, and error states are less visually heavy.

### Verification

- `pnpm --filter ./apps/frontend build` passes.

## Stage Deliverables

- `apps/frontend/src/layouts/WorkspaceLayout.tsx`
- `apps/frontend/src/layouts/Sidebar.tsx`
- `apps/frontend/src/views/assistant/AssistantView.tsx`
- `apps/frontend/src/views/assistant/assistant.css`
- `apps/frontend/src/views/assistant/components/*`
- `apps/frontend/src/components/chat/ChatComposer.tsx`
- `apps/frontend/src/components/chat/chat.css`
- `apps/frontend/src/styles/shell.css`
- `apps/frontend/src/styles/responsive.css`

## Not Included In This Stage

- Backend rebuild.
- RAG retrieval quality.
- GOV.UK citation verification.
- Streaming response final QA.
- Production accessibility pass for mobile drawers.
- Full browser visual QA across desktop/mobile.

## Next Stage

Proceed to Stage 02: backend rebuild.

