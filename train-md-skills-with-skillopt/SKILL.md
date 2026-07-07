---
name: train-md-skills-with-skillopt
description: Train, evolve, or optimize plain project Markdown skill files using SkillOpt. Use when the user asks to improve a .md skill document, create SkillOpt train/val/test data, generate hidden golden validation or test examples with subagents, configure SkillOpt model backends safely, create .env placeholders without reading secrets, run SkillOpt through uv, or review/adopt a trained Markdown skill.
---

# Train Markdown Skills with SkillOpt

## Core Rules

- Treat the user's target skill as an ordinary project `.md` file, not a Codex skill, unless the user explicitly says otherwise.
- Use `uv` for every Python or SkillOpt command. Do not run raw `python`, `pip`, or `skillopt-*` directly.
- Do not read, print, summarize, or inspect credential values. It is acceptable to check whether required variable names exist without exposing values.
- Prefer the SkillOpt-Sleep task-file workflow for arbitrary Markdown skills. It can optimize one `.md` file through `--target-skill-path` without building a custom benchmark environment.
- Isolate every training run with a unique run directory. Do not share SkillOpt-Sleep state, staging directories, task files, output roots, or writable caches between concurrent runs.
- Retain generated data and staged proposals after training unless the user explicitly asks to discard a run.
- Use full `skillopt-train` only when there is a benchmark-grade scoring environment or the user explicitly asks for the research trainer path.

## Default Workflow

Read `references/sleep-task-workflow.md` before acting.

Use this path when the user asks to train a normal project skill file:

1. Identify the target `.md` skill file and the project root.
2. Run `scripts/scaffold_skillopt_sleep.py` through `uv run` to create the task workspace, `.env` placeholders, train/val/test files, and blind golden-data prompt.
3. Build a reviewed TaskRecord JSON file with `train`, `val`, and `test` tasks.
4. Generate `val` and `test` golden data with an isolated subagent that does not see the target skill and is not told that the data validates training.
5. Set `"reviewed": true` only after inspecting/redacting the task file.
6. Run `skillopt-sleep dry-run`, then `skillopt-sleep run`, then review staged proposals before `adopt`.
7. Evaluate the untouched `test` split with `scripts/evaluate_sleep_tasks.py` before adopting into the real project.

## Full Benchmark Workflow

Read `references/full-skillopt-benchmark.md` only when the user needs the main `skillopt-train` trainer, a custom environment adapter, or benchmark-style train/val/test scoring.
