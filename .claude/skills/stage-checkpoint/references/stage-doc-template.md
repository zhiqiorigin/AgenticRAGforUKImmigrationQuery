# Stage Documentation Template

## `docs/tasks/README.md`

Include a stage index:

```md
# Project Task Stages

| Stage | Directory | Status | Meaning |
| --- | --- | --- | --- |
| 01 | `stage-01-frontend-foundation` | Completed baseline | Frontend foundation UI |
| 02 | `stage-02-backend-rebuild` | Planned | BFF, Python backend, RAG, streaming |
```

Include current upload suggestions:

```md
- Branch suggestion: `stage-01-frontend-foundation`
- Commit message suggestion: `feat(frontend): complete workspace assistant foundation`
- Tag suggestion: `stage-01-frontend-foundation`
```

## Stage `README.md`

```md
# Stage XX: Human Title

Date: YYYY-MM-DD

## Stage Goal

Short explanation of what this stage completes.

## Stage Status

Completed baseline / in progress / blocked.

## Completed Areas

### Area

- Concrete completed item.

## Verification

- `command` passed.

## Not Included In This Stage

- Explicit exclusions.

## Next Stage

Proceed to Stage YY: next title.
```

## `tasks.md`

```md
# Stage XX Tasks

- [x] Completed item.
- [ ] Follow-up item.
```

## `review.md`

```md
# Stage XX Review

## Findings

### 1. Finding title

`path/to/file`

Impact and recommendation.

## Review Conclusion

State whether this is upload-ready as a stage checkpoint.
```

## `upload-notes.md`

```md
# Stage XX Upload Notes

## Recommended Branch

`stage-XX-short-slug`

## Recommended Commit Message

`feat(scope): message`

## Suggested PR Title

`Stage XX: title`

## Suggested PR Summary

- What changed.
- Why it matters.

## Verification

- `command`

## Known Follow-Up

- Next-stage work.
```
