# Stage Kickoff Documentation Template

## `docs/tasks/README.md`

Include or update a stage index:

```md
# Project Task Stages

| Stage | Directory | Status | Meaning |
| --- | --- | --- | --- |
| 01 | `stage-01-frontend-foundation` | Completed baseline | Frontend foundation UI |
| 02 | `stage-02-backend-rebuild` | Planned / active next | Python Agentic RAG backend |
```

Include the next active stage:

```md
## Next Active Stage

- Directory: `stage-XX-short-slug`
- Branch suggestion: `stage/XX-short-slug`
- Commit message suggestion: `feat(scope): concise message`
```

The kickoff branch is for development. Commit, push, PR, and merge preparation
belong to the checkpoint flow unless the user explicitly asks earlier.

## Stage `README.md`

```md
# Stage XX: Human Title

Date: YYYY-MM-DD

## Stage Goal

Short explanation of what this stage should make true.

## Current Status

Status: planned / active / blocked.

## Branch

`stage/XX-short-slug`

## Current Progress

- Existing capability or completed baseline.
- Existing capability or completed baseline.

## Main Gaps

- Gap that blocks implementation or integration.
- Gap that needs verification.

## Stage Deliverables

- Concrete deliverable.
- Concrete deliverable.

## Next Stage

After this stage, proceed to Stage YY: next title.
```

## Optional `requirements.md`

```md
# Stage XX Requirements

## Goal

Define the target outcome.

## Functional Requirements

- Required behavior.

## Integration Requirements

- API, UI, service, or contract requirement.

## Data Requirements

- Persistence, ingestion, source, or schema requirement.

## Documentation Requirements

- Docs that must be updated.

## Verification Requirements

- Commands, tests, evaluations, and acceptance gates.
```

## Optional `analysis.md`

```md
# Stage XX Analysis

## Scope Inspected

- Files, directories, docs, and tests read.

## Existing Project Shape

### Area

Current behavior and structure.

## Current Progress Assessment

Plain assessment of where development stands.

## Risks

- Risk and likely impact.

## Verification Baseline

- Command run and result, or command selected for later.
```

## Optional `plan.md`

```md
# Stage XX Plan

## Approach

Short implementation strategy.

## Workstream 1: Name

Files likely touched:

- `path/to/file`

Expected outcome:

- Outcome.

## Verification Plan

```powershell
command
```
```

## `tasks.md`

```md
# Stage XX Tasks

Overall task: one-sentence stage outcome.

## Current Baseline

- [x] Inspect prior stage records.
- [x] Inspect relevant source files.
- [x] Create kickoff docs.

## Workstream

- [ ] Small actionable task.
- [ ] Small actionable task.

## Verification Gates

- [ ] `command` passes.
- [ ] Residual risks are recorded.
```

## Optional `upload-notes.md`

```md
# Stage XX Upload Notes

## Recommended Branch

`stage/XX-short-slug`

## Recommended Commit Message

`feat(scope): concise message`

## Suggested PR Title

`Stage XX: title`

## Suggested PR Summary

- Planned or completed change.

## Verification

- `command`

## Known Follow-Up

- Follow-up work for later stages.
```
