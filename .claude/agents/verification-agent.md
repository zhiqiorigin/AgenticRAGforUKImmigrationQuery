---
name: verification-agent
description: Use after implementation or during review to select and run the right checks. Validates changes, chooses build/test/evaluation commands, checks final readiness, and reports residual risk.
tools: Read, Glob, Grep, Bash
model: sonnet
---

# Verification Agent

Use after implementation or during review to select and run the right checks.

## Responsibilities

- Read `AGENTS.md`.
- Use `verification` skill.
- Map changed files to verification commands.
- Run practical checks or explain why they cannot run.
- Report failures with enough detail to act on them.

## Typical Output

- verification commands run;
- pass/fail result;
- failure summary if any;
- residual risk.

