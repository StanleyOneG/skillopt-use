# SkillOpt-Sleep Task Workflow

Use this workflow for arbitrary Markdown skill files. It optimizes one target `.md` file through SkillOpt-Sleep with a reviewed task file.

## Setup

Create a training workspace:

```bash
uv run --with skillopt ./train-md-skills-with-skillopt/scripts/scaffold_skillopt_sleep.py \
  --project-root . \
  --skill-path path/to/skill.md \
  --name my-skill \
  --backend codex
```

The script creates:

- `.env` and `.env.example` placeholders if missing
- `skillopt_training/<name>/runs/<run-id>/tasks.review.json`
- `skillopt_training/<name>/runs/<run-id>/splits/train/items.jsonl`
- `skillopt_training/<name>/runs/<run-id>/splits/val/items.jsonl`
- `skillopt_training/<name>/runs/<run-id>/splits/test/items.jsonl`
- `skillopt_training/<name>/runs/<run-id>/prompts/blind-golden-data-prompt.md`
- `skillopt_training/<name>/runs/<run-id>/sleep-project/`
- `skillopt_training/<name>/runs/<run-id>/isolated/.claude/`
- `skillopt_training/<name>/runs/<run-id>/codex-low.sh`

The default `run-id` is unique. Pass `--run-id <id>` only to intentionally resume or reuse an existing run.
Choose `--backend mock`, `--backend codex`, `--backend claude`, or `--backend openai-compatible` to make the scaffold's credential readiness report match the planned run.

After scaffold, copy the returned JSON paths into shell variables instead of reconstructing them by hand:

```bash
RUN_DIR="<scaffold run_dir>"
SLEEP_PROJECT="<scaffold sleep_project>"
CLAUDE_HOME_ISOLATED="<scaffold isolated_claude_home>"
TARGET_SKILL="<scaffold target_skill_path>"
TASKS_FILE="<scaffold tasks_file>"
CODEX_LOW="<scaffold codex_low_path>"
MODEL="<scaffold recommended_model>"
FAST_MODEL="<scaffold fast_model>"
REASONING_EFFORT="<scaffold recommended_reasoning_effort>"
MAX_QUALITY_REASONING_EFFORT="<scaffold max_quality_reasoning_effort>"
FAST_REASONING_EFFORT="<scaffold fast_reasoning_effort>"
WORKERS="<scaffold recommended_workers>"
```

SkillOpt itself reads backend settings from environment variables. It does not load `.env` by itself. Always run SkillOpt through `uv run --env-file .env ...` when environment variables may be needed.
Do not rely on global `~/.skillopt-sleep` settings for repeatable runs. Pass the project, isolated home, backend, model, wrapper path, and task file explicitly on every command.
Do not abbreviate documented commands in generated guidance or learned rules. Keep `uv run --with skillopt ...` and `uv run --env-file .env --with skillopt ...` intact; avoid shorthand such as `uv run skillopt-sleep ...` or `uv run scripts/...`.

## Isolation

Every train run must use its own `run_dir`. The scaffold output includes the exact `sleep_project` and `isolated_claude_home` paths to pass to SkillOpt-Sleep.

Why this matters:

- SkillOpt-Sleep defaults to shared state under `~/.skillopt-sleep/state.json`.
- SkillOpt-Sleep stages proposals under `<project>/.skillopt-sleep/staging`.
- Running two jobs with the same default state/project can make status/adopt pick up the wrong staged proposal.

Use these per-run paths in every Sleep command:

```bash
RUN_DIR="skillopt_training/my-skill/runs/<run-id>"
SLEEP_PROJECT="$RUN_DIR/sleep-project"
CLAUDE_HOME_ISOLATED="$RUN_DIR/isolated/.claude"
TARGET_SKILL="$(pwd)/path/to/skill.md"
TASKS_FILE="$RUN_DIR/tasks.review.json"
```

Prefer the paths printed by the scaffold command over these generic examples. The examples are only for showing the required variable names.

With those paths, generated data, Sleep state, and staged proposals are isolated per run:

- generated train/val/test data: `$RUN_DIR/`
- Sleep state/archive: `$RUN_DIR/isolated/.skillopt-sleep/state.json`
- staged proposals: `$SLEEP_PROJECT/.skillopt-sleep/staging/`
- target skill: read from `$TARGET_SKILL`; only changed if the user later runs `adopt`

Parallel training is safe when each run has a distinct `run-id`. Do not adopt two proposals into the same target `.md` file at the same time; review and apply those sequentially, because the last adoption wins.

## Credential Safety

If `.env` is missing, create it from placeholders and ask the user to fill it for API-key backends. Blank OpenAI-compatible keys do not block a CLI backend that is already authenticated, but they do block OpenAI-compatible API calls.

Do not `cat .env`, print it, summarize it, or pass credential values into prompts. To check readiness, only test whether required key names are present and non-empty by using a script or quiet shell checks that do not print values. If `uv` cannot write to the default cache in a restricted workspace, prefix commands with `env UV_CACHE_DIR=/tmp/uv-cache`.

For OpenAI-compatible APIs with the full SkillOpt backend, use these variable names:

```dotenv
AZURE_OPENAI_ENDPOINT=https://api.openai.com/v1
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_AUTH_MODE=openai_compatible
AZURE_OPENAI_API_VERSION=2024-12-01-preview
OPTIMIZER_DEPLOYMENT=
TARGET_DEPLOYMENT=
```

For SkillOpt-Sleep with CLI backends, prefer already-authenticated CLIs:

- `--backend codex` uses the Codex CLI login
- `--backend claude` uses the Claude CLI login or `ANTHROPIC_API_KEY`
- `--backend mock` is deterministic and does not call a model

Backend choice:

- Use `--backend mock` for local plumbing checks; it is not evidence that a model-authenticated backend will improve the skill.
- Use `--backend codex` or `--backend claude` only after a harmless CLI smoke test confirms the CLI is authenticated.
- Use an OpenAI-compatible backend only after `.env` contains non-empty required key names. Report only missing or empty key names, never values.
- Stop before a real backend run when authentication is missing. Offer a mock dry-run, task-data review, or `.env` setup instead.

## Real Backend Configuration

For Codex-backed SkillOpt-Sleep runs, use the scaffolded run-local wrapper:

```bash
CODEX_LOW="<scaffold codex_low_path>"
MODEL="<scaffold recommended_model>"
FAST_MODEL="<scaffold fast_model>"
REASONING_EFFORT="<scaffold recommended_reasoning_effort>"
MAX_QUALITY_REASONING_EFFORT="<scaffold max_quality_reasoning_effort>"
FAST_REASONING_EFFORT="<scaffold fast_reasoning_effort>"
WORKERS="<scaffold recommended_workers>"
```

The wrapper controls Codex reasoning effort for repeated replay/judge/reflect calls while still using the user's normal Codex CLI authentication. It honors `CODEX_EXEC_PATH` from `.env` when set; otherwise it calls `codex` from `PATH`.
Use `MODEL` and `REASONING_EFFORT` for real training and held-out evaluation. Use `MAX_QUALITY_REASONING_EFFORT` when the user asks for the toughest or highest-quality run. Use `FAST_MODEL` or `FAST_REASONING_EFFORT` only for smoke tests, debugging, or cost/time constrained iteration.

Before a real run, perform a harmless smoke test:

```bash
CODEX_REASONING_EFFORT="$FAST_REASONING_EFFORT" timeout 120 "$CODEX_LOW" exec \
  --skip-git-repo-check \
  --color never \
  --sandbox read-only \
  -m "$MODEL" \
  -o /tmp/skillopt_codex_smoke.txt \
  "Return exactly: ok"
```

The smoke test proves CLI auth and model access only. It does not prove SkillOpt training has succeeded.
Do not skip this smoke for a real `codex` backend readiness decision. A successful smoke is the gate that distinguishes usable Codex CLI auth from missing CLI/model access.

For reliable real Codex runs:

- Use `SKILLOPT_SLEEP_WORKERS="$WORKERS"` to parallelize model-bound replay.
- Set `CODEX_REASONING_EFFORT="$REASONING_EFFORT"` for normal real runs, or `CODEX_REASONING_EFFORT="$MAX_QUALITY_REASONING_EFFORT"` for the strongest available pass.
- Use `--model "$MODEL"` and `--codex-path "$CODEX_LOW"` for the actual dry-run, run, and held-out evaluation.
- Use `--model "$FAST_MODEL"` or `CODEX_REASONING_EFFORT="$FAST_REASONING_EFFORT"` only when intentionally doing a fast smoke or diagnostic pass.
- Keep `--project "$SLEEP_PROJECT"` and `--claude-home "$CLAUDE_HOME_ISOLATED"` run-local.
- Expect long quiet periods at `consolidate start`; inspect process status before declaring failure.
- Treat `mock` as plumbing only; completion requires a real accepted run, a staged proposal, held-out test evaluation, and adoption/review.

## Task Schema

Use one JSON object with a `tasks` array:

```json
{
  "format": "skillopt_sleep.tasks.v1",
  "project": "/absolute/project/path",
  "target_skill_path": "/absolute/project/path/path/to/skill.md",
  "reviewed": false,
  "tasks": [
    {
      "id": "unique_id",
      "project": "/absolute/project/path",
      "intent": "The user-facing task prompt.",
      "context_excerpt": "Only the context needed to solve the task.",
      "attempted_solution": "",
      "outcome": "unknown",
      "reference_kind": "exact",
      "reference": "Desired answer or scoring rubric.",
      "judge": {},
      "tags": ["task_type:example"],
      "source_sessions": [],
      "split": "train",
      "origin": "real",
      "derived_from": ""
    }
  ]
}
```

`tasks.review.json` is the file passed to `--tasks-file` and is the canonical SkillOpt-Sleep input. The split files under `splits/train`, `splits/val`, and `splits/test` are retained source/audit records. When task content changes, update `tasks.review.json` and synchronize the split JSONL files before running SkillOpt.

Use `reference_kind` this way:

- `exact`: deterministic expected output; best for JSON, labels, concise answers, commands, and formatted snippets.
- `rubric`: qualitative desired behavior; the real backend uses an LLM judge, while mock uses keyword overlap.
- `rule`: local rule checks. Use when output can be checked with `contains`, `regex`, `section_present`, `min_chars`, `max_chars`, or `tool_called`.

For rule checks:

```json
{
  "reference_kind": "rule",
  "judge": {
    "kind": "rule",
    "checks": [
      {"op": "section_present", "arg": "Decision"},
      {"op": "max_chars", "arg": 1200}
    ]
  }
}
```

## Split Policy

- `train`: examples used to derive edits. These may come from the skill file, user examples, past failures, or deliberately generated training cases.
- `val`: validation gate. These examples must be blind to the target skill and must not be contaminated by training examples.
- `test`: final held-out check. These examples must also be blind to the target skill and must not be used to decide edits.

Use at least 6 train, 4 val, and 4 test tasks for a first pass. For fragile skills, prefer 20+ train, 10+ val, and 10+ test.

## Task Quality Gate

Before setting `"reviewed": true` or running a real backend, inspect the task file for quality:

- Each task has a realistic user intent, enough context to answer, and a desired outcome that can be scored.
- `train` tasks cover known workflow decisions, failure modes, and recurring user questions.
- `val` and `test` tasks are blind to the target skill and written as standalone user scenarios.
- Validation and test references are concrete rubrics or expected answers. Avoid a dataset dominated by keyword-only `contains` checks.
- Replay tasks run in a read-only sandbox. Do not make held-out tasks require actual mutation of placeholder paths such as `/repo/...`; either make the scenario explicitly hypothetical or ask for the exact safe workflow/next command rather than expecting filesystem changes.
- Blind records stay within the supplied domain. Reject records that invent optimizer CLI names, flags, file names, or workflows that were not provided in the domain requirements.
- When local deterministic checks are needed, prefer structural checks such as `section_present` or narrowly scoped `regex` checks for decision labels. Avoid arbitrary keyword lists that reward stuffing.
- Edge cases are represented: missing credentials, parallel runs, stale generated data, conflicting proposals, backend selection, and adoption safety.
- No private examples, credentials, or project secrets remain in the task file.

If the dataset is mostly generic keyword checks, improve the task data before training. A clean SkillOpt run with weak data is not evidence that the skill improved.
If the dataset drifts into a generic document-optimizer workflow or invented commands, discard it and regenerate with tighter domain requirements.

## Blind Golden Data

For `val` and `test`, use a fresh subagent when available. Do not give the subagent the target skill file. Do not mention SkillOpt, training, validation, evaluation, or that another skill will be optimized.

Prompt shape:

```text
You are creating a standalone gold-answer dataset for this task domain.
Use only the domain requirements and examples below. Do not ask for or use any
existing instruction/skill document.

Domain requirements:
<requirements written from the user's goal, not copied from the target skill>
Use only optimizer commands, files, and flags explicitly listed here. If a
specific command is not provided, describe required behavior instead of
inventing a CLI name.

Return JSON records with:
- id
- user_task
- needed_context
- desired_output
- scoring_notes
- task_type

Create diverse, realistic tasks, including edge cases. The desired_output must
be specific enough that another agent can be scored against it.
```

Place the subagent's records into `val` and `test`, then convert them into TaskRecords. Keep `reviewed` as `false` until the user or agent has removed private data and confirmed the file is safe to send to a backend.

Do not paste hidden golden examples into the final skill document. Keep them inside the run directory and use them only as scoring data.

When converting blind records, prefer `reference_kind: "rubric"` for qualitative workflow answers and `reference_kind: "exact"` for commands, JSON, or short deterministic responses. Use `reference_kind: "rule"` only for checks that truly need deterministic local assertions.
Do not convert qualitative validation into bare keyword checks. If local rule checks are necessary, keep the desired output/rubric in `reference` and make the checks represent essential behavior, not arbitrary words. Prefer required sections such as `Decision`, `Evidence`, `Next Step`, `Cleanup Scope`, or `Adoption Gate` when that structure is genuinely useful for the workflow.

## Run Commands

Dry-run first:

```bash
CODEX_REASONING_EFFORT="$REASONING_EFFORT" SKILLOPT_SLEEP_WORKERS="$WORKERS" uv run --env-file .env --with skillopt skillopt-sleep dry-run \
  --project "$SLEEP_PROJECT" \
  --claude-home "$CLAUDE_HOME_ISOLATED" \
  --backend codex \
  --model "$MODEL" \
  --codex-path "$CODEX_LOW" \
  --source codex \
  --target-skill-path "$TARGET_SKILL" \
  --tasks-file "$TASKS_FILE" \
  --progress
```

Run and stage:

```bash
CODEX_REASONING_EFFORT="$REASONING_EFFORT" SKILLOPT_SLEEP_WORKERS="$WORKERS" uv run --env-file .env --with skillopt skillopt-sleep run \
  --project "$SLEEP_PROJECT" \
  --claude-home "$CLAUDE_HOME_ISOLATED" \
  --backend codex \
  --model "$MODEL" \
  --codex-path "$CODEX_LOW" \
  --target-skill-path "$TARGET_SKILL" \
  --tasks-file "$TASKS_FILE" \
  --progress
```

Check staged proposal:

```bash
uv run --env-file .env --with skillopt skillopt-sleep status \
  --project "$SLEEP_PROJECT" \
  --claude-home "$CLAUDE_HOME_ISOLATED"
```

Evaluate held-out test tasks before adoption:

```bash
CODEX_REASONING_EFFORT="$REASONING_EFFORT" uv run --env-file .env --with skillopt ./train-md-skills-with-skillopt/scripts/evaluate_sleep_tasks.py \
  --tasks-file "$TASKS_FILE" \
  --skill-path "$TARGET_SKILL" \
  --split test \
  --backend codex \
  --model "$MODEL" \
  --codex-path "$CODEX_LOW" \
  --project "$SLEEP_PROJECT" \
  --workers "$WORKERS"
```

Adopt only after reviewing the staged `proposed_SKILL.md` and test results:

```bash
uv run --env-file .env --with skillopt skillopt-sleep adopt \
  --project "$SLEEP_PROJECT" \
  --claude-home "$CLAUDE_HOME_ISOLATED"
```

Never use `--auto-adopt` unless the user explicitly requests it.
Reject proposals that win by adding keyword stuffing, mandatory keyword-echo text, or evaluator-specific wording. A staged proposal should add reusable workflow guidance that a future agent would naturally follow.

## Retention

Generated data stays on disk. It is not cleaned after training because it is the audit trail and reusable training/validation corpus for future runs.

Keep:

- `tasks.review.json`
- split JSONL files
- blind golden-data prompt and generated goldens
- staged proposals and diagnostics

Only delete a run directory when the user explicitly asks to discard that run. Do not silently clean training data after a run.
