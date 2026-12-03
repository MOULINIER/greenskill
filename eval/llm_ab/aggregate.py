"""Consolidate several A/B result directories into one report.

GreenSkill rows are split by skill version (v1 = first round, v1.1 = after the generic
revision of SKILL.md triggered by round 1). Usage:
  py eval/llm_ab/aggregate.py OUT_DIR --v1 DIR... --v11 DIR... --base DIR...
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import run_ab
from _common import write_json


def load(directory: Path) -> list[dict]:
    path = directory / "runs.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--v1", nargs="+", type=Path, default=[])
    parser.add_argument("--v11", nargs="+", type=Path, default=[])
    parser.add_argument("--base", nargs="+", type=Path, default=[])
    args = parser.parse_args()
    rows: list[dict] = []
    sources = [(d, "v1") for d in args.v1] + [(d, "v1.1") for d in args.v11] + [(d, None) for d in args.base]
    seen = set()
    for directory, version in sources:
        for row in load(directory):
            if row["status"] == "setup_error":
                continue
            if row["condition"] == "greenskill":
                if version is None:
                    continue
                row["condition"] = f"greenskill-{version}"
            elif version is not None and directory not in args.base:
                # Baseline rows found in a round-1 directory are still baselines.
                pass
            key = (directory.name, row["app"], row["condition"], row["rep"])
            if key in seen:
                continue
            seen.add(key)
            row["source"] = directory.name
            rows.append(row)
    conditions = ["none", "green-claude", "greenskill-v1", "greenskill-v1.1"]
    rows.sort(key=lambda r: (r["app"], r["condition"], r["source"]))
    per_app = {}
    for app in sorted({r["app"] for r in rows}):
        per_app[app] = run_ab.summarize([r for r in rows if r["app"] == app], conditions)
    data = {"model": "sonnet", "max_turns": 40, "prompt": run_ab.PROMPT,
            "sources": [str(d) for d, _ in sources],
            "apps": {}, "conditions": run_ab.summarize(rows, conditions), "per_app": per_app,
            "problems": [f"{r['app']} / {r['condition']} / {r['source']} · {r['status']}"
                         + (f" · {r['errors'][0][-240:]}" if r["errors"] else "")
                         for r in rows if r["status"] != "success" or r["errors"]]}
    args.out.mkdir(parents=True, exist_ok=True)
    write_json(args.out / "summary.json", data)
    with (args.out / "runs.jsonl").open("w", encoding="utf-8") as fh:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False), file=fh)
    text = run_ab.markdown(data)
    for app, summary in per_app.items():
        text += f"\n\n# Détail : {app}\n\n" + run_ab.markdown({**data, "conditions": summary, "problems": []}).split("\n", 3)[-1]
    (args.out / "summary.md").write_text(text, encoding="utf-8")
    print(args.out / "summary.md")


if __name__ == "__main__":
    main()
