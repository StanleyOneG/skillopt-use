# Full SkillOpt Benchmark Workflow

Use this only when the user needs the main `skillopt-train` trainer instead of the SkillOpt-Sleep task-file workflow.

## When To Use

Use full `skillopt-train` when:

- The target task has a deterministic or programmatic scorer.
- The user has enough examples to maintain real train/val/test splits.
- A built-in SkillOpt environment matches the problem, or you are prepared to add a custom environment adapter to a SkillOpt source checkout.

For arbitrary project `.md` skills without an existing scorer, use `references/sleep-task-workflow.md` instead.

## Source Checkout

The packaged CLI registers built-in environments by name. A generated custom adapter will not run from an arbitrary folder unless it is registered in a SkillOpt source checkout or the CLI is patched.

Use a source checkout for custom environments:

```bash
git clone https://github.com/microsoft/SkillOpt.git
cd SkillOpt
uv sync
```

If dependencies are not installed, use `uv`; do not use `pip` directly.

## Environment Variables

SkillOpt reads backend settings from `os.environ`. It does not load `.env` itself. Run commands with `uv run --env-file /path/to/.env ...`.

Create `.env` with placeholders if missing, then stop and ask the user to fill it. Do not read or print credential values.
If `uv` cannot write to the default cache in a restricted workspace, prefix commands with `env UV_CACHE_DIR=/tmp/uv-cache`.

OpenAI-compatible example:

```dotenv
AZURE_OPENAI_ENDPOINT=https://api.openai.com/v1
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_AUTH_MODE=openai_compatible
AZURE_OPENAI_API_VERSION=2024-12-01-preview
OPTIMIZER_DEPLOYMENT=
TARGET_DEPLOYMENT=
```

Azure API-key example:

```dotenv
AZURE_OPENAI_ENDPOINT=
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_AUTH_MODE=api_key
AZURE_OPENAI_API_VERSION=2024-12-01-preview
OPTIMIZER_DEPLOYMENT=
TARGET_DEPLOYMENT=
```

## Data

Create:

```text
skillopt_training/<name>/runs/<run-id>/data/
  train/items.jsonl
  val/items.jsonl
  test/items.jsonl
```

The exact item schema belongs to the custom adapter. Keep `val` and `test` blind to the target skill. Generate them through an isolated subagent using only domain requirements, not the target skill content.

Use a unique `run-id` and unique `out_root` for every parallel training run. Do not share an `out_root`, `split_output_dir`, or writable benchmark cache between concurrent runs. Sharing a read-only source dataset is fine.

## Custom Adapter

A minimal environment adapter must:

- Load `train`, `val`, and `test`.
- Build train/eval batches.
- Run the target model with the current skill document.
- Score every rollout with `hard` in `{0,1}` and `soft` in `[0,1]`.
- Return enough failure metadata for SkillOpt reflection.

Patch the SkillOpt source checkout so the adapter is registered in `scripts/train.py` and `scripts/eval_only.py`, then point config `env.name` to that registered name.

## Config

Use structured YAML:

```yaml
model:
  backend: azure_openai
  optimizer: ${OPTIMIZER_DEPLOYMENT}
  target: ${TARGET_DEPLOYMENT}
  optimizer_backend: openai_chat
  target_backend: openai_chat
  azure_openai_endpoint: ${AZURE_OPENAI_ENDPOINT}
  azure_openai_api_version: ${AZURE_OPENAI_API_VERSION}
  azure_openai_auth_mode: ${AZURE_OPENAI_AUTH_MODE}

train:
  num_epochs: 2
  batch_size: 8
  seed: 42

gradient:
  minibatch_size: 4
  analyst_workers: 4
  failure_only: false

optimizer:
  learning_rate: 4
  min_learning_rate: 1
  lr_scheduler: cosine
  skill_update_mode: patch

evaluation:
  use_gate: true
  gate_metric: hard
  sel_env_num: 8
  test_env_num: 8
  eval_test: true

env:
  name: your_registered_env
  skill_init: /absolute/path/to/skill.md
  split_mode: split_dir
  split_dir: /absolute/path/to/skillopt_training/<name>/runs/<run-id>/data
  out_root: /absolute/path/to/skillopt_training/<name>/runs/<run-id>/outputs
```

If `${...}` substitution is not implemented in the selected config path, do not put secrets in YAML. Keep secrets in `.env` and pass non-secret model/config values through `--cfg-options`.

## Commands

From the SkillOpt source checkout:

```bash
uv run --env-file /path/to/project/.env --with-editable . skillopt-train \
  --config /path/to/config.yaml \
  --skill_init /absolute/path/to/skill.md \
  --split_dir /absolute/path/to/data/<bench-name> \
  --out_root /absolute/path/to/outputs/<bench-name>
```

Evaluate the best skill:

```bash
uv run --env-file /path/to/project/.env --with-editable . skillopt-eval \
  --config /path/to/config.yaml \
  --skill /absolute/path/to/outputs/<bench-name>/best_skill.md \
  --split valid_unseen \
  --split_dir /absolute/path/to/data/<bench-name>
```

Review diffs manually before replacing the user's original `.md` file.

Generated benchmark data and outputs are retained by default under the run directory. Do not delete them unless the user asks to discard that run.
