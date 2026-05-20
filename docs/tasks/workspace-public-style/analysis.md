# Workspace Public Style Alignment Analysis

## Current Public Style

- Public pages use a cool GOV.UK-inspired palette:
  `#fbfdff`, `#eef5fb`, `#102033`, `#5f7084`, `#0f62fe`, and related blue
  borders.
- Public navigation is white, fixed, lightly blurred, with deep navy text and a
  bright blue primary workspace button.
- Landing sections use restrained shadows, 8-14px radii, light blue panels,
  deep navy headings, and bright blue interactive accents.

## Current Workspace Style

- Workspace global tokens still use a warm paper palette with maroon primary
  accents: `#f4f0e8`, `#4f3442`, `#b08a4a`.
- The app shell uses a dark blue sidebar but content panels retain warm
  backgrounds.
- Chat, dashboard cards, citations, status pills, and form controls inherit the
  warm token set, which makes workspace feel separate from the public product.

## Risks

- Broad CSS token changes can affect every workspace route at once.
- Chat Markdown and tables need enough contrast and overflow protection after
  color changes.
- Mobile layout must keep navigation usable without changing route behavior.

## Relevant Files

- `apps/frontend/src/styles/tokens.css`
- `apps/frontend/src/styles/shell.css`
- `apps/frontend/src/styles/panels.css`
- `apps/frontend/src/styles/chat.css`
- `apps/frontend/src/styles/workspace-pages.css`
- `apps/frontend/src/styles/responsive.css`
- `apps/frontend/src/index.css`
