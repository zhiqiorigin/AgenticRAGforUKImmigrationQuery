# Stage 01 Frontend Review

## Findings

### 1. Empty keyboard submission path

`apps/frontend/src/components/chat/ChatComposer.tsx`

The submit button is disabled for empty input, but the Enter key path can still
call `onSubmit()` without checking `value.trim()`.

Recommended fix:

- Guard `handleSubmit`.
- Guard `handleKeyDown`.
- Do not submit while `isLoading` is true.

### 2. Possible mojibake in visible strings

Several Chinese strings appeared mojibaked when read from the shell. The main
files to verify are:

- `apps/frontend/src/components/chat/ChatComposer.tsx`
- `apps/frontend/src/components/chat/ChatWindow.tsx`
- `apps/frontend/src/views/assistant/AssistantView.tsx`
- `apps/frontend/src/layouts/Sidebar.tsx`

Recommended fix:

- Confirm whether this is terminal encoding or actual file content.
- Move visible Chinese strings into the i18n dictionaries where practical.
- Verify rendered browser text before the next upload.

### 3. Mobile drawers need production accessibility

The left navigation drawer and right summary drawer are visually implemented,
but still need:

- Escape key close.
- Focus return to trigger button.
- Focus trap while open.
- In-drawer close button.

### 4. `Advanced` composer control is visual only

The `进阶` control currently does not open a mode menu or change chat mode.
This is acceptable for Stage 01, but should be wired once backend mode behavior
is stable.

### 5. Browser visual QA still needed

Build verification passed, but real browser QA still needs to cover:

- desktop assistant;
- mobile left drawer;
- mobile right drawer;
- expanded composer;
- real successful response;
- failed response;
- long message thread scrolling.

## Review Conclusion

Stage 01 is a good frontend foundation checkpoint. It should be uploaded as a
frontend baseline, then backend work can continue. Before production readiness,
fix the empty submit path, verify text encoding, harden drawer accessibility,
and run browser QA.

