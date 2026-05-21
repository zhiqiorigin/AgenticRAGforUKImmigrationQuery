---
name: ukvisacompass-stage-checkpoint
description: Use when finishing a UKVisaCompass task, milestone, or implementation stage and the user wants progress summarized, stage documents generated under docs/tasks, frontend/backend review findings captured, and git branch/commit/push management prepared or performed.
---

# UKVisaCompass Stage Checkpoint

Use this skill at the end of a task or stage to close the work cleanly: update
task progress, summarize completed work, record review and verification, and
prepare the git/PR checkpoint when requested.

## Workflow

1. Identify scope and repository state.
   - Determine whether this closes an existing stage or updates one in
     progress.
   - Prefer `docs/tasks/stage-XX-short-slug/` with two-digit stage numbers.
   - Run `git status -sb`.
   - Run `git diff --stat`.
   - Inspect relevant files before summarizing.
   - Do not assume all dirty files belong to the checkpoint if the worktree is
     mixed. Ask the user when scope is unclear.

2. Update task progress and stage status before summarizing.
   - Open the stage `tasks.md`.
   - Mark completed subtasks as `[x]` only when the work is actually done.
   - Leave incomplete, deferred, or blocked items unchecked.
   - Add newly discovered follow-up tasks if they are still relevant.
   - Update the stage `README.md` status: completed baseline, active, blocked,
     or ready for upload.
   - If the stage scope changed, update `requirements.md`, `analysis.md`, or
     `plan.md` instead of letting them become stale.

3. Verify before documenting completion.
   - Use the repository verification skill when relevant.
   - Frontend: run `pnpm --filter ./apps/frontend build`.
   - BFF: run `pnpm --filter ./apps/backend build` and relevant tests.
   - Python backend: run `python -m pytest` from `apps/backend-python`.
   - RAG/policy behavior: run relevant evals when practical.
   - If verification cannot run, document why.

4. Update summary, review, and upload docs.
   - Record what changed by area or module.
   - Separate completed work from follow-up work.
   - Include verification commands and results.
   - Include residual risks that matter for the next stage.
   - Write findings by severity in `review.md`.
   - Update `upload-notes.md` with branch, commit, PR summary, verification,
     and known follow-up text when upload planning is useful.
   - Use `references/stage-doc-template.md` for content structure.

5. Prepare git checkpoint only when requested or clearly in scope.
   - Prefer branch names like `stage-XX-short-slug`.
   - Stage only intended files.
   - Commit after verification and docs are ready.
   - Push with `git push -u origin <branch>`.
   - If `gh` is unavailable, provide the GitHub PR URL manually.

## Essential Document Meanings

- The stage README is the executive summary for upload/review.
- `tasks.md` is the source of truth for what is done, deferred, blocked, or
  still open.
- `review.md` is the code-review and residual-risk record.
- `upload-notes.md` is the branch, commit, PR title, PR summary, and known
  follow-up text.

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
- task list updates;
- verification command and result;
- review findings summary;
- branch name;
- commit hash and message;
- push result and PR URL when available;
- what should happen in the next stage.
