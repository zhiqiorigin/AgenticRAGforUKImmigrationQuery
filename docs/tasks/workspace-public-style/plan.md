# Workspace Public Style Alignment Plan

## Approach

Use the public page CSS as the design baseline and update only workspace styling
surfaces. Keep components and route behavior stable.

## File-Level Changes

- Update global workspace tokens to the public light-blue/navy/blue palette.
- Restyle workspace shell, sidebar, headers, cards, buttons, chat messages, and
  panels to match public surfaces.
- Improve mobile shell behavior so the sidebar becomes compact and usable.
- Leave backend/API/state code untouched.

## Alternatives Considered

- Reuse public CSS classes directly inside workspace components. Rejected
  because workspace is an app shell with different layout needs.
- Redesign workspace views and component hierarchy. Deferred because the first
  requirement is style consistency, not workflow rebuilding.

## Verification

- Run frontend build.
- Review resulting CSS changes for public-style consistency and no unrelated
  churn.
