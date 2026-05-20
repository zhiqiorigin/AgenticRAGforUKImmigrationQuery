# Workspace Public Style Alignment Requirements

## Goal

Bring the workspace UI into the same visual system as the completed public
pages.

## Scope

- Align workspace color tokens, typography, surfaces, buttons, cards, chat, and
  shell layout with the public page style.
- Keep existing routes, API behavior, stores, and data flow unchanged.
- Preserve task-oriented workspace screens for overview, assistant, materials,
  policy library, reliability review, conversations, and operations.

## Assumptions

- The public landing and public page CSS are the source of truth for brand
  direction: light blue canvas, deep navy copy, bright blue actions, white
  surfaces, subtle blue borders, 8px radius, and restrained shadows.
- This task is a visual normalization pass, not a redesign of product
  workflows.

## Verification

- Run `pnpm --filter ./apps/frontend build`.
- Inspect the changed workspace styles for consistency with public tokens and
  responsive behavior.
