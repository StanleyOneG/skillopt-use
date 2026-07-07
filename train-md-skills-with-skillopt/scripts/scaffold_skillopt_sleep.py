#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import time
from pathlib import Path


ENV_TEMPLATE = """# Fill this file yourself. Agents must not read or print values.
# SkillOpt reads environment variables; run commands with:
# uv run --env-file .env --with skillopt ...

# OpenAI-compatible SkillOpt backend
AZURE_OPENAI_ENDPOINT=https://api.openai.com/v1
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_AUTH_MODE=openai_compatible
AZURE_OPENAI_API_VERSION=2024-12-01-preview
OPTIMIZER_DEPLOYMENT=
TARGET_DEPLOYMENT=

# Optional SkillOpt-Sleep / CLI backends
ANTHROPIC_API_KEY=
CODEX_EXEC_PATH=
"""


CODEX_LOW_WRAPPER = """#!/usr/bin/env bash
set -euo pipefail

CODEX_BIN="${CODEX_EXEC_PATH:-codex}"
CODEX_REASONING_EFFORT="${CODEX_REASONING_EFFORT:-high}"

if [[ "${1:-}" == "exec" ]]; then
  shift
  exec "$CODEX_BIN" exec -c "model_reasoning_effort=\\"$CODEX_REASONING_EFFORT\\"" "$@"
fi

exec "$CODEX_BIN" "$@"
"""


BLIND_PROMPT = """You are creating a standalone gold-answer dataset for this task domain.
Use only the domain requirements and examples below. Do not ask for or use any
existing instruction/skill document.

Domain requirements:
<write requirements here without copying the target skill>

Return JSON records with:
- id
- user_task
- needed_context
- desired_output
- scoring_notes
- task_type

Create diverse, realistic tasks, including edge cases. The desired_output must
be specific enough that another agent can be scored against it.
"""


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "md-skill"


def default_run_id() -> str:
    return time.strftime("%Y%m%d-%H%M%S", time.gmtime()) + f"-{os.getpid()}"


def parse_env_key_status(path: Path) -> dict[str, bool]:
    keys: dict[str, bool] = {}
    if not path.exists():
        return keys
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key):
            keys[key] = bool(value.strip())
    return keys


def write_if_missing(path: Path, content: str) -> bool:
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scaffold a SkillOpt-Sleep workspace for a Markdown skill."
    )
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--skill-path", required=True)
    parser.add_argument("--name", default="")
    parser.add_argument(
        "--run-id",
        default="",
        help="Stable run id to resume/reuse. Defaults to a unique UTC timestamp.",
    )
    parser.add_argument(
        "--backend",
        default="codex",
        choices=["codex", "claude", "mock", "openai-compatible"],
        help="Backend planned for the run. Controls which missing/empty env keys are reported as blocking.",
    )
    parser.add_argument("--required-env", nargs="*", default=[
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_API_KEY",
        "AZURE_OPENAI_AUTH_MODE",
        "OPTIMIZER_DEPLOYMENT",
        "TARGET_DEPLOYMENT",
    ])
    args = parser.parse_args()

    project = Path(args.project_root).expanduser().resolve()
    skill_path = Path(args.skill_path).expanduser()
    if not skill_path.is_absolute():
        skill_path = (project / skill_path).resolve()
    if not skill_path.exists():
        raise SystemExit(f"skill path does not exist: {skill_path}")
    if skill_path.suffix.lower() != ".md":
        raise SystemExit(f"target skill must be a .md file: {skill_path}")

    name = slugify(args.name or skill_path.stem)
    run_id = slugify(args.run_id or default_run_id())
    skill_root = project / "skillopt_training" / name
    root = skill_root / "runs" / run_id
    split_root = root / "splits"
    prompt_dir = root / "prompts"
    sleep_project = root / "sleep-project"
    isolated_claude_home = root / "isolated" / ".claude"
    isolated_sleep_state = root / "isolated" / ".skillopt-sleep" / "state.json"
    codex_low_path = root / "codex-low.sh"
    sleep_project.mkdir(parents=True, exist_ok=True)
    isolated_claude_home.mkdir(parents=True, exist_ok=True)
    isolated_sleep_state.parent.mkdir(parents=True, exist_ok=True)
    if write_if_missing(codex_low_path, CODEX_LOW_WRAPPER):
        codex_low_path.chmod(0o755)
    for split in ("train", "val", "test"):
        write_if_missing(split_root / split / "items.jsonl", "")
    write_if_missing(prompt_dir / "blind-golden-data-prompt.md", BLIND_PROMPT)

    payload = {
        "format": "skillopt_sleep.tasks.v1",
        "project": str(project),
        "target_skill_path": str(skill_path),
        "reviewed": False,
        "tasks": [],
    }
    tasks_path = root / "tasks.review.json"
    write_if_missing(tasks_path, json.dumps(payload, indent=2) + "\n")

    env_example = project / ".env.example"
    env_file = project / ".env"
    created_example = write_if_missing(env_example, ENV_TEMPLATE)
    created_env = write_if_missing(env_file, ENV_TEMPLATE)

    key_status = parse_env_key_status(env_file)
    required_env = args.required_env if args.backend == "openai-compatible" else []
    missing = [key for key in required_env if key not in key_status]
    empty = [key for key in required_env if key_status.get(key) is False]
    placeholder_keys = [key for key in args.required_env if key not in key_status or key_status.get(key) is False]

    result = {
        "skill_training_root": str(skill_root),
        "run_id": run_id,
        "workspace": str(root),
        "run_dir": str(root),
        "target_skill_path": str(skill_path),
        "sleep_project": str(sleep_project),
        "isolated_claude_home": str(isolated_claude_home),
        "isolated_sleep_state": str(isolated_sleep_state),
        "staging_root": str(sleep_project / ".skillopt-sleep" / "staging"),
        "tasks_file": str(tasks_path),
        "splits": str(split_root),
        "blind_prompt": str(prompt_dir / "blind-golden-data-prompt.md"),
        "codex_low_path": str(codex_low_path),
        "recommended_model": "gpt-5.5",
        "fast_model": "gpt-5.4-mini",
        "recommended_reasoning_effort": "high",
        "max_quality_reasoning_effort": "xhigh",
        "fast_reasoning_effort": "low",
        "recommended_workers": 4,
        "planned_backend": args.backend,
        "env_created": created_env,
        "env_example_created": created_example,
        "missing_env_keys": missing,
        "empty_env_keys": empty,
        "placeholder_env_keys": placeholder_keys,
        "env_needs_user_fill_for_planned_backend": bool(missing) or bool(empty),
        "note": "Run data is kept under run_dir and is not auto-deleted. Use target_skill_path, sleep_project, isolated_claude_home, and codex_low_path in SkillOpt-Sleep commands to avoid cross-run interference and slow opaque Codex calls. Do not read or print .env values. Fill missing/empty .env keys only when using the backend that requires them. Fill tasks.review.json, review/redact it, then set reviewed=true.",
    }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
