# Application Guided Workflow Tasks

Overall task: deliver a JSON-driven Student visa process that combines forms
and evidence preparation in an ordered UI.

## Baseline

- [x] Inspect Stage 03 records and current branch.
- [x] Inspect application types, templates, store actions, view, and CSS.
- [x] Define implementation boundary for the file-selection pilot.
- [x] Create focused task documentation.

## Schema and Renderer

- [x] Add the versioned workflow JSON contract and Student visa template.
- [x] Add the route template resolver and validation.
- [x] Implement ordered stage navigation and completion calculation.
- [x] Render fields and materials inside their configured stage.
- [x] Add a clearly labelled local material file-selection entry.
- [x] Preserve proposal, history, export, and non-Student fallback behavior.
- [x] Add JSON-declared input, textarea, select, radio, and file controls.
- [x] Extract an independent renderer with typed data and mutation props.
- [x] Add a control registry so additional field controls can be registered centrally.

## Verification

- [x] Frontend lint passes.
- [x] Frontend build passes.
- [x] Patch formatting passes.
- [x] Residual browser/upload risks are recorded.
