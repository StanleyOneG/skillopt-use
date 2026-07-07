# SkillOpt-Sleep Task Workflow

Use this workflow for arbitrary Markdown skill files. It optimizes one target `.md` file through SkillOpt-Sleep with a reviewed task file.

## Setup

Create a training workspace:

```bash
uv run --with skillopt ./train-md-skills-with-skillopt/scripts/scaffold_skillopt_sleep.py \
  --project-root . \
  --skill-path path/to/skill.md \
  --name my-skill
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

The default `run-id` is unique. Pass `--run-id <id>` only to intentionally resume or reuse an existing run.

SkillOpt itself reads backend settings from environment variables. It does not load `.env` by itself. Always run SkillOpt through `uv run --env-file .env ...`.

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

With those paths, generated data, Sleep state, and staged proposals are isolated per run:

- generated train/val/test data: `$RUN_DIR/`
- Sleep state/archive: `$RUN_DIR/isolated/.skillopt-sleep/state.json`
- staged proposals: `$SLEEP_PROJECT/.skillopt-sleep/staging/`
- target skill: read from `$TARGET_SKILL`; only changed if the user later runs `adopt`

Parallel training is safe when each run has a distinct `run-id`. Do not adopt two proposals into the same target `.md` file at the same time; review and apply those sequentially, because the last adoption wins.

## Credential Safety

If `.env` is missing, create it from placeholders and ask the user to fill it. Do not continue with real backend calls until they say it is filled.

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

## Blind Golden Data

For `val` and `test`, use a fresh subagent when available. Do not give the subagent the target skill file. Do not mention SkillOpt, training, validation, evaluation, or that another skill will be optimized.

Prompt shape:

```text
You are creating a standalone gold-answer dataset for this task domain.
Use only the domain requirements and examples below. Do not ask for or use any
existing instruction/skill document.

Domain requirements:
<requirements written from the user's goal, not copied from the target skill>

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

## Run Commands

Dry-run first:

```bash
uv run --env-file .env --with skillopt skillopt-sleep dry-run \
  --project "$SLEEP_PROJECT" \
  --claude-home "$CLAUDE_HOME_ISOLATED" \
  --backend codex \
  --source codex \
  --target-skill-path "$TARGET_SKILL" \
  --tasks-file "$TASKS_FILE" \
  --progress
```

Run and stage:

```bash
uv run --env-file .env --with skillopt skillopt-sleep run \
  --project "$SLEEP_PROJECT" \
  --claude-home "$CLAUDE_HOME_ISOLATED" \
  --backend codex \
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
uv run --env-file .env --with skillopt ./train-md-skills-with-skillopt/scripts/evaluate_sleep_tasks.py \
  --tasks-file "$TASKS_FILE" \
  --skill-path "$TARGET_SKILL" \
  --split test \
  --backend codex
```

Adopt only after reviewing the staged `proposed_SKILL.md` and test results:

```bash
uv run --env-file .env --with skillopt skillopt-sleep adopt \
  --project "$SLEEP_PROJECT" \
  --claude-home "$CLAUDE_HOME_ISOLATED"
```

Never use `--auto-adopt` unless the user explicitly requests it.

## Retention

Generated data stays on disk. It is not cleaned after training because it is the audit trail and reusable training/validation corpus for future runs.

Keep:

- `tasks.review.json`
- split JSONL files
- blind golden-data prompt and generated goldens
- staged proposals and diagnostics

Only delete a run directory when the user explicitly asks to discard that run. Do not silently clean training data after a run.
