"""Re-score A/B trials whose agent finished but whose runner died before measuring.

Reuses run_ab's oracle and scoring functions on the sandboxes left in the scratch
directory (no new LLM call). Appends rows to the run's runs.jsonl and rewrites the
summary.

Usage: py eval/llm_ab/rescore.py <results_dir> <scratch_dir>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_ab  # noqa: E402
from _common import command, write_json  # noqa: E402
from scoring import changes, scenario, score  # noqa: E402

APPS = run_ab.ROOT / "dataset/apps"


def claude_info(logs: Path) -> dict:
    data = {}
    try:
        loaded = json.loads((logs / "claude.json").read_text(encoding="utf-8-sig"))
        data = loaded if isinstance(loaded, dict) else {}
    except (OSError, ValueError):
        pass
    usage = data.get("usage") or {}
    keys = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
    tokens = {k: usage.get(k) for k in keys}
    known = [v for v in tokens.values() if type(v) is int]
    status = "success"
    if data.get("subtype") == "error_max_turns":
        status = "max_turns"
    elif not data or data.get("is_error") or data.get("subtype") != "success":
        status = "claude_error"
    return {"status": status, "exit_code": None, "subtype": data.get("subtype"), "usage": tokens,
            "total_tokens": sum(known) if known else None,
            "cost_usd": data.get("total_cost_usd", data.get("cost_usd")),
            "num_turns": data.get("num_turns"), "duration_ms": data.get("duration_ms"),
            "elapsed_ms": data.get("duration_ms")}


def main() -> None:
    output, scratch = Path(sys.argv[1]), Path(sys.argv[2])
    journal = output / "runs.jsonl"
    rows = [json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines() if line.strip()]
    done = {(r["app"], r["condition"], r["rep"]) for r in rows}
    env = run_ab.clean_git_env()
    oracles: dict[str, run_ab.Oracle] = {}
    for sandbox in sorted((scratch / "work").iterdir()):
        app_name, rest = sandbox.name.split("-", 1)
        condition, rep = rest.rsplit("-", 1)
        if (app_name, condition, int(rep)) in done:
            continue
        app = APPS / app_name
        if app_name not in oracles:
            oracles[app_name] = run_ab.build_oracle(app, scratch / "rescore-oracle", 300)
        oracle = oracles[app_name]
        logs = output / "details" / sandbox.name
        row = {"app": app_name, "condition": condition, "rep": int(rep), "model": "sonnet",
               "sandbox": str(sandbox), "oracle_errors": oracle.errors, "errors": [], "rescored": True}
        row["claude"] = claude_info(logs)
        row["status"] = row["claude"]["status"]
        base = command(["git", "rev-list", "--max-parents=0", "HEAD"], sandbox, env=env).stdout.split()[0]
        row["base_commit"] = base
        counts, intervals, patch = changes(sandbox, base, oracle.smells, env)
        row["diff"] = counts
        (logs / "changes.patch").write_text(patch, encoding="utf-8")
        candidate = {}
        try:
            candidate = scenario(app, sandbox / "src", 300)
        except run_ab.ERRORS as error:
            row["errors"].append(f"Scénario après correction : {error}")
            row["status"] = "scenario_error"
        row["scenario"] = candidate
        row.update(score(oracle.smells, intervals, oracle.original, candidate, oracle.solution))
        rows.append(row)
        with journal.open("a", encoding="utf-8") as fh:
            print(json.dumps(row, ensure_ascii=False), file=fh, flush=True)
        print(f"{sandbox.name} — {row['status']}", flush=True)
    rows.sort(key=lambda r: (r["app"], r["condition"], r["rep"]))
    data = {"model": "sonnet", "max_turns": 40, "prompt": run_ab.PROMPT, "reps": 1,
            "baseline_commit": run_ab.BASELINE_COMMIT,
            "apps": {n: {"original": o.original, "solution": o.solution,
                         "smell_count": len(o.smells), "errors": o.errors} for n, o in oracles.items()},
            "conditions": run_ab.summarize(rows, list(run_ab.CONDITIONS)),
            "problems": [f"{r['app']} / {r['condition']} / {r['rep']} · {r['status']}"
                         + (f" · {' / '.join(r['errors'])}" if r["errors"] else "")
                         for r in rows if r["status"] != "success" or r["errors"]]}
    write_json(output / "summary.json", data)
    (output / "summary.md").write_text(run_ab.markdown(data), encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
