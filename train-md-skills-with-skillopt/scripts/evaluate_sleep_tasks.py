#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from skillopt_sleep.backend import get_backend
from skillopt_sleep.replay import aggregate_scores, replay_batch
from skillopt_sleep.tasks_file import load_tasks_file


def norm_split(value: str) -> str:
    return {"replay": "train", "holdout": "val", "valid_seen": "val", "valid_unseen": "test"}.get(value, value)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate a Markdown skill on a SkillOpt-Sleep task split."
    )
    parser.add_argument("--tasks-file", required=True)
    parser.add_argument("--skill-path", required=True)
    parser.add_argument("--split", default="test", choices=["train", "val", "test", "all"])
    parser.add_argument("--backend", default="mock")
    parser.add_argument("--model", default="")
    parser.add_argument("--codex-path", default="")
    parser.add_argument("--azure-endpoint", default="")
    parser.add_argument("--project", default=".")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()

    tasks, meta = load_tasks_file(args.tasks_file)
    if args.split != "all":
        tasks = [task for task in tasks if norm_split(task.split) == args.split]
    if not tasks:
        raise SystemExit(f"no tasks found for split: {args.split}")

    skill = Path(args.skill_path).expanduser().read_text(encoding="utf-8")
    backend = get_backend(
        args.backend,
        model=args.model,
        codex_path=args.codex_path,
        azure_endpoint=args.azure_endpoint,
        project_dir=str(Path(args.project).expanduser().resolve()),
    )
    pairs = replay_batch(backend, tasks, skill, "", workers=args.workers)
    hard, soft = aggregate_scores(pairs)

    output = {
        "tasks_file": str(Path(args.tasks_file).expanduser().resolve()),
        "target_skill_path": meta.get("target_skill_path", args.skill_path),
        "split": args.split,
        "backend": backend.name,
        "n_tasks": len(tasks),
        "hard": hard,
        "soft": soft,
        "results": [
            {
                "id": task.id,
                "split": norm_split(task.split),
                "hard": result.hard,
                "soft": result.soft,
                "why": result.fail_reason or result.judge_rationale,
            }
            for task, result in pairs
        ],
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
