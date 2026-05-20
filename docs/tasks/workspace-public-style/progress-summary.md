# Workspace Frontend Progress Summary

Date: 2026-05-20

## Scope

This summary records the current frontend state before backend/RAG work is
rebuilt. The focus is the workspace shell and assistant chat experience under
`apps/frontend`.

## Completed Frontend Work

### Workspace shell

- Reworked the workspace shell toward the current white, blue, and navy product
  direction.
- Updated the desktop sidebar with brand mark, icon navigation, account card,
  improved active states, and refined scrollbar styling.
- Added mobile workspace navigation:
  - desktop keeps the fixed left sidebar;
  - mobile shows a top bar with a menu button;
  - tapping the menu opens a left-side drawer with overlay;
  - navigation closes the drawer.

### Assistant layout

- Rebuilt `AssistantView` into a two-column desktop layout:
  - main chat canvas;
  - right workspace summary rail.
- Fixed the earlier layout issue where the chat input and right cards were
  clipped by inherited grid rows.
- Converted the right summary rail into a mobile right-side drawer:
  - desktop keeps cards visible;
  - mobile exposes a `状态` button;
  - tapping it opens the status/recent-chat panel from the right.

### Chat input

- Reworked the composer toward a ChatGPT-like input:
  - pill-shaped single-line default state;
  - left `+` action button;
  - centered text input;
  - `进阶` control;
  - send button using project blue.
- Removed unused `Search policy` and voice buttons.
- Added dynamic multiline behavior:
  - one to two lines stay compact;
  - longer input expands into a two-row composer with text area on top and
    controls on the bottom.
- Replaced the `+` character with CSS-drawn lines for accurate visual centering.

### Chat message display

- Restyled conversation messages closer to a ChatGPT-style flow:
  - user messages are compact right-aligned blue bubbles;
  - assistant responses are lighter, content-first blocks;
  - failed assistant messages use a lighter red warning treatment.
- Refined scrollbars for sidebar and chat content.

### Right rail cards

- Added/updated status and recent conversation cards:
  - `签证状态检查清单`;
  - `最近对话`;
  - `新建对话`.
- Removed the `Answer mode` select from the status card.
- Reduced the right rail width to fit better with the main chat area.

## Verification Completed

- `pnpm --filter ./apps/frontend build` passed after the latest frontend changes.

## Current Frontend Code Review

### Findings

1. Empty Enter submission can still call submit.

   File: `apps/frontend/src/components/chat/ChatComposer.tsx`

   `handleKeyDown` calls `onSubmit()` when Enter is pressed, but it does not
   check `value.trim()`. The submit button is disabled for empty input, but the
   keyboard path can still submit an empty question.

   Recommended fix: guard both `handleSubmit` and `handleKeyDown` with
   `if (!value.trim() || isLoading) return`.

2. Several visible strings appear mojibaked in source reads.

   Files:

   - `apps/frontend/src/components/chat/ChatComposer.tsx`
   - `apps/frontend/src/components/chat/ChatWindow.tsx`
   - `apps/frontend/src/views/assistant/AssistantView.tsx`
   - `apps/frontend/src/layouts/Sidebar.tsx`

   Examples include `杩涢樁`, `鎮ㄧ殑...`, `鐘舵€?`, and `涓枃`. If this is the
   actual file content rather than terminal display, users will see broken
   Chinese labels in the UI.

   Recommended fix: replace these literals with dictionary keys or clean UTF-8
   strings, then verify in browser.

3. Mobile drawers need stronger accessibility behavior.

   Files:

   - `apps/frontend/src/layouts/WorkspaceLayout.tsx`
   - `apps/frontend/src/views/assistant/AssistantView.tsx`

   The left and right drawers open/close visually, but they do not yet support
   Escape-to-close, focus management, or an explicit close button inside the
   drawer. This is acceptable for visual prototyping, but should be fixed before
   production.

4. `进阶` is currently a visual control only.

   File: `apps/frontend/src/components/chat/ChatComposer.tsx`

   The control looks interactive but does not change mode, open a menu, or
   expose the existing chat mode state. Users may expect it to do something.

   Recommended fix: either wire it to mode selection or make it visually passive
   until backend mode behavior is ready.

5. Browser visual QA is still incomplete.

   The frontend build passes, but the final mobile drawer behavior, expanded
   composer state, and scroll positioning should still be verified in a real
   browser at desktop and mobile widths.

## Current Progress

- Frontend visual shell: mostly complete for the current reference direction.
- Assistant desktop layout: complete for current design pass.
- Assistant mobile structure: implemented, needs browser QA.
- Chat input behavior: implemented, needs browser QA and empty-submit guard.
- Chat message styling: implemented, needs real response/error state QA.
- Backend integration: not complete; frontend currently exposes network errors
  when backend endpoints are unavailable.
- RAG/policy answer quality: blocked on backend rebuild.

## Suggested Next Work Order

1. Rebuild or stabilize backend services first:
   - BFF routing;
   - Python FastAPI RAG endpoint;
   - streaming/chat request contract;
   - error shape normalization.
2. After backend is stable, verify frontend chat end to end:
   - empty prompt guard;
   - successful answer;
   - streaming answer;
   - failed answer;
   - citations and reliability metadata when available.
3. Finish frontend hardening:
   - clean mojibake strings;
   - drawer accessibility;
   - browser screenshots for desktop/mobile;
   - real message state QA.

## Residual Risk

The current frontend is suitable as a visual and interaction baseline. It should
not be treated as production-complete until backend integration is restored and
the assistant flow is verified with real API responses, citations, streaming,
and error handling.
