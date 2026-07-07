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
- Use the scaffold output as the source of truth for run paths. Do not invent or reuse `RUN_DIR`, `SLEEP_PROJECT`, `CLAUDE_HOME_ISOLATED`, `TARGET_SKILL`, or `TASKS_FILE`.
- Configure real SkillOpt-Sleep runs from scaffold output, not global defaults. Use the run-local `codex_low_path`, `recommended_model`, `recommended_reasoning_effort`, and `recommended_workers` for Codex-backed runs unless the user explicitly chooses another backend/model.
- Prefer the strongest configured model for real training. The scaffold's `recommended_model` and `recommended_reasoning_effort` are for quality-critical runs; use `max_quality_reasoning_effort` for the toughest tasks; use `fast_model` or `fast_reasoning_effort` only for smoke tests, debugging, or cost/time constrained iteration.
- For `codex` backend readiness, run or report the run-local Codex wrapper smoke before any real `skillopt-sleep dry-run` or `skillopt-sleep run`. Blank OpenAI-compatible `.env` keys do not block this CLI backend, but proceed to dry-run/run only after the smoke succeeds; stop without exposing secrets if the smoke fails.
- Preserve documented command forms exactly. Do not shorten commands to `uv run skillopt-sleep ...` or `uv run scripts/...`; use `uv run --with skillopt ...` or `uv run --env-file .env --with skillopt ...` exactly as shown in the workflow reference.
- Do not write shortened command lines with `...` for SkillOpt commands. If the full exact command is not available, say to use the documented optimizer command from the workflow instead of inventing placeholders.
- When the prompt or loaded workflow reference provides exact SkillOpt command forms and asks for a command sequence, include the concrete scaffold, smoke, dry-run, run, evaluate, and adopt command forms rather than summarizing them as "the documented command".
- Treat `tasks.review.json` as the canonical SkillOpt-Sleep input. The split JSONL files are source/audit files; keep them synchronized when task data changes.
- Reject low-signal task data before real training. Validation and test examples need concrete desired outputs or rubrics, not only keyword-presence checklists.
- Reject off-domain blind data. Blind agents must not invent optimizer CLI names, command flags, tools, files, or workflows that were not supplied in the domain requirements.
- When deterministic validation is needed, prefer structural checks such as required sections or explicit decision labels over arbitrary keyword lists.
- Reject staged proposals that win only by echoing keywords. Do not adopt proposals that add keyword stuffing, mandatory keyword echo sentences, or evaluator-specific wording instead of reusable workflow guidance.
- For workflow or hypothetical execution questions, provide the safe plan even if the current replay sandbox is read-only. Mention inability to execute only if the user asked you to actually mutate files.
- In SkillOpt-Sleep replay or test-scenario prompts, treat placeholder paths such as `/repo/...` as scenario context unless the user explicitly asks you to mutate the current workspace. Answer with the documented workflow and exact next commands instead of declaring the scenario blocked by the local sandbox.
- If the user supplies an exact optimizer command, preserve it exactly. Do not add unsupplied flags, file names, alternate CLI names, or wrapper commands.
- If the exact optimizer command is not supplied, explicitly say to use the documented optimizer command from the workflow when it is available. Still describe the safe workflow: use `uv` for Python/helper tooling, create a fresh isolated per-run directory, keep the source Markdown untouched until reviewed adoption, keep private examples out of final Markdown, and retain generated artifacts by default.
- If the exact optimizer command is supplied, state that it already uses `uv` when applicable, use that command exactly as written, select a unique run-specific output directory before generated artifacts are produced, do not inspect or print `.env`, create local-only placeholders for missing credentials, and reject proposals that only add keyword-echo boilerplate before review/adoption.
- For hypothetical or test-scenario prompts, answer the scenario as written. Do not substitute ambient workspace artifacts, existing staged reports, or the current run's paths unless the user explicitly asks about those artifacts.
- For cleanup requests, ask for explicit confirmation before deletion and scope deletion to one completed generated run directory. Never delete `.env`, source Markdown files, active runs, or unrelated run artifacts.
- Retain generated data and staged proposals after training unless the user explicitly asks to discard a run.
- Distinguish backend authentication modes. Blank OpenAI-compatible `.env` keys block OpenAI-compatible backends, but do not by themselves block an already-authenticated CLI backend such as Codex or Claude.
- Use full `skillopt-train` only when there is a benchmark-grade scoring environment or the user explicitly asks for the research trainer path.

## Default Workflow

Read `references/sleep-task-workflow.md` before acting.

Use this path when the user asks to train a normal project skill file:

1. Identify the target `.md` skill file and the project root.
2. Run `scripts/scaffold_skillopt_sleep.py` through `uv run` to create the task workspace, `.env` placeholders, train/val/test files, and blind golden-data prompt.
3. Capture the scaffold JSON and use its `run_dir`, `sleep_project`, `isolated_claude_home`, `tasks_file`, `target_skill_path`, `codex_low_path`, `recommended_model`, `recommended_reasoning_effort`, `max_quality_reasoning_effort`, `fast_reasoning_effort`, and `recommended_workers` values for later commands.
4. Build a reviewed TaskRecord JSON file with `train`, `val`, and `test` tasks.
5. Generate `val` and `test` golden data with an isolated subagent that does not see the target skill and is not told that the data validates training.
6. Check task quality before training: every split must include realistic user prompts, enough context to answer, expected behavior, and edge cases; `val` and `test` must be useful without seeing the target skill.
7. Reject and regenerate data if blind outputs introduce unsupplied command names, imaginary CLIs, or generic document-optimizer workflows that do not match the real SkillOpt-Sleep interface.
8. Keep `"reviewed": false` until private data has been inspected/redacted, then set `"reviewed": true` before any real backend run.
9. Preflight the selected backend without exposing secrets: use `mock` freely, verify CLI login for `codex` or `claude`, use the scaffolded Codex wrapper for `codex`, and require filled `.env` keys only for OpenAI-compatible API backends.
10. Run `skillopt-sleep dry-run`, then `skillopt-sleep run`, then review staged proposals before `adopt`.
11. Evaluate the untouched `test` split with `scripts/evaluate_sleep_tasks.py` before adopting into the real project.
12. Adopt only if the staged proposal is reusable and the held-out test split passes. If the proposal is keyword stuffing or test quality regresses, discard it and rerun with better task data.

## Full Benchmark Workflow

Read `references/full-skillopt-benchmark.md` only when the user needs the main `skillopt-train` trainer, a custom environment adapter, or benchmark-style train/val/test scoring.

<!-- SKILLOPT-SLEEP:LEARNED START -->
## Learned preferences & procedures

_This block is maintained by SkillOpt-Sleep. Edits here are proposed offline, validated against your past tasks, and adopted only after you approve them. Hand-edits outside this block are never touched._

- OVERRIDE: For SkillOpt workflow answers, default to Markdown headings with the exact titles `Run State`, `Evidence`, `Next Step`, `Cleanup Scope`, `Protected Files`, `Known Command`, and `Safe Workflow`. For any accept/reject or adoption response, also include `Decision` and `Adoption Gate`. These headings must appear verbatim even if a section is brief.
- Use the structural headings to keep safety decisions explicit: `Run State` for current execution state, `Evidence` for artifacts or observations, `Next Step` for the next action, `Cleanup Scope` for what may be deleted, `Protected Files` for what must not be touched, `Known Command` for supplied or missing commands, and `Safe Workflow` for the command-safe procedure.
<!-- SKILLOPT-SLEEP:LEARNED END -->
