# Application Guided Workflow Analysis

## Existing Shape

- `ApplicationView.tsx` separates fields, workflow steps, and materials into
  independent tabs, forcing users to reconstruct the actual sequence.
- `CaseWorkflow` already has stable field, step, and material IDs.
- Student template data already contains all pilot fields and materials.
- Material binary upload and persistence do not exist in the BFF contract.

## Approach

Add a presentation schema above the existing workflow model. The JSON schema
references existing IDs and groups them into user-facing stages. The renderer
calculates completion from the existing field/material state and delegates all
mutations to the existing store.

## Risks

- A JSON template can reference a missing ID. The renderer must ignore missing
  items and expose a development warning rather than crash.
- File inputs cannot survive reload and cannot be persisted as binary data.
  Only the selected filename and readiness state are recorded in this pilot.
- Existing non-Student routes need a legacy fallback until their templates are
  authored.
