---
name: ukvisacompass-stage-kickoff
description: Use when starting a new UKVisaCompass task, milestone, or implementation stage and the user wants the work clarified, scoped, analyzed, planned, and recorded under docs/tasks before coding begins. Triggers when asked to begin a stage, define the next stage, create a task plan, issue task requirements, inspect current progress, or prepare staged task documents.
---

# UKVisaCompass Stage Kickoff

Use this skill at the beginning of a non-trivial task or stage to prepare the
work branch and turn the request into a concrete implementation charter: scope,
current-state analysis, plan, task checklist, and verification gates.

## Workflow

1. Identify the task scope.
   - Restate the user goal, desired outcome, affected app(s), assumptions, and
     likely verification.
   - Identify the affected area: frontend, BFF, Python backend/RAG, shared
     packages, docs, or cross-workspace.
   - Use the relevant repository skill for that area before writing detailed
     docs.

2. Inspect current repository state.
   - Run `git status -sb`.
   - Read existing `docs/tasks/README.md` and any relevant stage directory.
   - Inspect relevant source files before deciding what the next work is.
   - Do not assume dirty files belong to the new task; ignore unrelated changes
     unless they affect the scope.

3. Prepare the stage branch.
   - Choose a branch name that matches the stage, preferably
     `stage-XX-short-slug`.
   - If already on the correct branch, keep using it.
   - If the branch exists locally, switch to it after checking that doing so
     will not overwrite unrelated work.
   - If the branch does not exist, create it from the current safe base branch.
   - Do not commit, push, merge, rebase, or delete branches during kickoff
     unless the user explicitly asks.
   - If the worktree has unrelated dirty changes that make branch switching
     risky, stop and ask how to proceed.

4. Choose the stage directory.
   - Prefer `docs/tasks/stage-XX-short-slug/`.
   - Use two-digit stage numbers.
   - If the stage already exists, update it instead of creating a duplicate.
   - If the user is continuing a stage, mark it as active/in progress rather
     than completed.

5. Write or update kickoff docs.
   - Always create or update:
     - `docs/tasks/README.md`
     - `docs/tasks/stage-XX-short-slug/README.md`
     - `docs/tasks/stage-XX-short-slug/tasks.md`
   - Add optional docs only when they are useful:
     - `requirements.md` for complex or changing requirements;
     - `analysis.md` when current-state findings need to be preserved;
     - `plan.md` when there are multiple workstreams or implementation choices;
     - `review.md` when closing or reviewing a stage;
     - `upload-notes.md` when branch/commit/PR planning is needed.
   - Use `references/kickoff-doc-template.md` for structure.
   - Keep the docs operational: what exists, what is missing, what to change,
     how to verify, and what is intentionally out of scope.

6. Build the task table and verification gates.
   - Start with completed kickoff items such as inspecting prior records,
     inspecting source, selecting or running baseline verification, and creating
     kickoff docs.
   - Break remaining work into small checkable subtasks grouped by workstream.
   - Do not mark implementation items complete until the code is actually
     changed and verified.

7. Decide whether to implement immediately.
   - If the user only asked for kickoff planning, stop after the docs and report
     the next recommended first task.
   - If the user asked to start implementation too, proceed from the first
     highest-value task after the kickoff docs are in place.

## Essential Document Meanings

- `README.md` is the stage charter and current status.
- `requirements.md` defines what must be true.
- `analysis.md` records what was inspected and what exists now.
- `plan.md` explains the implementation approach.
- `tasks.md` is the active checklist.
- `upload-notes.md` prepares branch/commit/PR text when useful.

Default to the minimum useful set. For small or narrow stages, `README.md` and
`tasks.md` are enough. Add more files only when the complexity, risk, or upload
workflow justifies them. If verification is not run during kickoff, record it as
a future gate rather than implying the stage is validated.

## Output To User

After kickoff, report:

- stage name and directory;
- branch name and whether it was created or reused;
- current progress assessment;
- key gaps or risks;
- created or updated docs;
- verification command run or selected;
- recommended first implementation task.
