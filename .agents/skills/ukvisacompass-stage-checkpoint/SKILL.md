---
name: ukvisacompass-stage-checkpoint
description: Use when finishing a UKVisaCompass task, milestone, or implementation stage and the user wants progress summarized, stage documents generated under docs/tasks, frontend/backend review findings captured, and git branch/commit/push management prepared or performed.
---

# UKVisaCompass Stage Checkpoint

Use this skill at the end of a task or stage to turn completed work into a
clean checkpoint: documentation, review notes, task progress, verification
record, and git management.

## Workflow

1. Identify stage scope.
   - Determine whether this is a new stage or an update to an existing one.
   - Prefer stage directories named `docs/tasks/stage-XX-short-slug/`.
   - Use two-digit stage numbers: `stage-01-frontend-foundation`,
     `stage-02-backend-rebuild`, etc.

2. Inspect repository state.
   - Run `git status -sb`.
   - Run `git diff --stat`.
   - Inspect relevant files before summarizing.
   - Do not assume all dirty files belong to the checkpoint if the worktree is
     mixed. Ask the user when scope is unclear.

3. Verify before documenting completion.
   - Use the repository verification skill when relevant.
   - Frontend: run `pnpm --filter ./apps/frontend build`.
   - BFF: run `pnpm --filter ./apps/backend build` and relevant tests.
   - Python backend: run `python -m pytest` from `apps/backend-python`.
   - RAG/policy behavior: run relevant evals when practical.
   - If verification cannot run, document why.

4. Write or update stage docs.
   - Create or update:
     - `docs/tasks/README.md`
     - `docs/tasks/stage-XX-short-slug/README.md`
     - `docs/tasks/stage-XX-short-slug/tasks.md`
     - `docs/tasks/stage-XX-short-slug/review.md`
     - `docs/tasks/stage-XX-short-slug/upload-notes.md`
   - Use `references/stage-doc-template.md` for content structure.
   - Keep docs concrete: changed areas, verification, known risks, next stage.

5. Review code before git checkpoint.
   - Lead with findings by severity.
   - Include file references and line numbers when possible.
   - Separate production blockers from acceptable stage follow-ups.
   - Record findings in `review.md`.

6. Prepare git checkpoint.
   - Branch naming:
     - Preferred: `stage-XX-short-slug`.
     - Avoid slash branch names if local refs conflict.
   - Commit message:
     - `feat(frontend): complete workspace assistant foundation`
     - `feat(backend): complete rag service rebuild`
     - `docs(stage): record stage XX checkpoint`
   - Stage only intended files.
   - Commit after verification and docs are ready.
   - Push with `git push -u origin <branch>`.
   - If `gh` is unavailable, provide the GitHub PR URL manually.

## Documentation Rules

- The stage README is the executive summary for upload/review.
- `tasks.md` is the checklist.
- `review.md` is the code-review and residual-risk record.
- `upload-notes.md` is the branch, commit, PR title, PR summary, and known
  follow-up text.
- Keep old one-off task directories only if they still add useful detail; new
  uploads should use stage directories.

## Git Safety

- Never commit directly to `main` unless the user explicitly asks.
- Never use destructive git commands.
- Never stage unrelated dirty files silently.
- If `git add`, `git commit`, or `git push` requires approval, request it.
- If GitHub CLI is missing, still push with git when possible and give the PR
  creation URL.

## Output To User

After completion, report:

- stage name and directory;
- verification command and result;
- review findings summary;
- branch name;
- commit hash and message;
- push result and PR URL when available;
- what should happen in the next stage.

