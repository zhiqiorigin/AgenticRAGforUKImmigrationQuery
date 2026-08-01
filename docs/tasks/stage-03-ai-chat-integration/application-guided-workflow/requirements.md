# Application Guided Workflow Requirements

## Functional Requirements

- Present the application as one ordered process rather than separate field,
  step, and material management screens.
- Each process stage must show its required fields and related materials.
- Users can save fields, select a material file, update material readiness, and
  move between stages without losing the current application state.
- Show stage-level and application-level completion clearly.
- Keep AI proposals and version history available as secondary views.

## Configuration Requirements

- A versioned JSON template defines route, locale, stage order, field IDs,
  material IDs, completion requirements, and stage actions.
- Field definitions declare `input`, `textarea`, `select`, or `radio` controls,
  including labels, options, placeholders, help text, and required state.
- Material definitions declare the `file` control and accepted file extensions.
- The renderer must not contain Student-visa-specific field or material IDs.
- Unknown or missing configured IDs must fail softly in the UI.
- The renderer must be an independent component that receives workflow data and
  mutation callbacks through typed props rather than reading the store directly.

## Integration Requirements

- Reuse the existing `CaseWorkflow`, Zustand actions, and BFF case sync.
- Do not change API field names or route enums.
- Do not imply binary file upload until a BFF upload endpoint exists.

## Verification

- `pnpm --filter ./apps/frontend lint`
- `pnpm --filter ./apps/frontend build`
- Browser QA of the Student visa flow when a browser session is available.
