"""Vérification et mesure des corrections par l'oracle des applications."""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path
from typing import Any

from _common import ROOT, command, relative_name

sys.path.insert(0, str(ROOT / "bench"))
from process_metrics import measure_process

METRICS = ("sql_queries", "http_out", "bytes_out", "server_cpu_ms", "wall_ms")
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@")
GIT = ["git", "-c", "core.autocrlf=false"]


def scenario_command(app: Path, src: Path) -> list[str]:
    return [sys.executable, "-B", str(app / "run_scenario.py"), "--src", str(src)]


def scenario(app: Path, src: Path, timeout: float) -> dict[str, Any]:
    sample = measure_process(scenario_command(app, src), app, timeout, wait_for_tree=False)
    data = json.loads(sample.stdout)
    if not isinstance(data, dict) or data.get("checksum") in (None, ""):
        raise ValueError(f"{app.name} : scénario sans checksum")
    return data


def changes(sandbox: Path, base_commit: str, smells: list[dict[str, Any]],
            env: dict[str, str]) -> tuple[dict[str, int], dict[str, list[tuple[int, int]]], str]:
    # Inclut les ajouts sans perdre les changements déjà commités par l'assistant.
    command([*GIT, "add", "-A", "--", "src"], sandbox, env=env)
    diff = [*GIT, "diff", "--cached", "--no-ext-diff", "--no-textconv", "--no-renames",
            "--no-color", base_commit]
    stats = command([*diff, "--numstat", "-z", "--", "src"], sandbox, env=env).stdout
    counts = dict(added=0, deleted=0, files=0, binary_files=0)
    for row in stats.split("\0"):
        if not row:
            continue
        added, deleted, _ = row.split("\t", 2)
        counts["files"] += 1
        if added == "-":
            counts["binary_files"] += 1
        else:
            counts["added"] += int(added)
            counts["deleted"] += int(deleted)
    counts["lines_changed"] = counts["added"] + counts["deleted"]
    patch = command([*diff, "--", "src"], sandbox, env=env).stdout
    intervals: dict[str, list[tuple[int, int]]] = {}
    for file in sorted({smell["file"] for smell in smells}):
        body = command([*diff, "--unified=0", "--", file], sandbox, env=env).stdout
        intervals[file] = []
        for line in body.splitlines():
            if m := HUNK.match(line):
                start = int(m[1])
                count = int(m[2]) if m[2] is not None else 1
                # Une insertion est située entre deux lignes du code d'origine.
                end = start + (count - 1 if count else 1)
                intervals[file].append((start, end))
    return counts, intervals, patch


def measured(data: dict[str, Any], key: str) -> float | None:
    value = data.get(key)
    if type(value) in (float, int) and math.isfinite(value):
        return value
    return None


def metric_delta(name: str, original: dict[str, Any], candidate: dict[str, Any],
                 solution: dict[str, Any], valid: bool) -> dict[str, Any]:
    before, after, target = (measured(data, name) for data in (original, candidate, solution))
    improvement = before - after if before is not None and after is not None else None
    theoretical = before - target if before is not None and target is not None else None
    fraction = (improvement / theoretical if valid and improvement is not None
                and theoretical is not None and theoretical > 0 else None)
    return {"original": before, "candidate": after, "solution": target,
            "improvement": improvement, "improvement_pct": (
                100 * improvement / before if improvement is not None and before else None),
            "delta_vs_solution": after - target if after is not None and target is not None else None,
            "solution_improvement": theoretical, "fraction_of_solution": fraction}


def normalize_smells(rows: list[dict[str, Any]], app: Path) -> list[dict[str, Any]]:
    result = []
    for row in rows:
        file = relative_name(row["file"], app)
        if not file.startswith("src/") or not (app / file).is_file():
            raise ValueError(f"vérité terrain hors de src ou fichier absent : {file}")
        if (type(row["line"]) is not int or row["line"] < 1
                or row["detection"] not in ("static", "llm")
                or not isinstance(row["metric"], str)):
            raise ValueError(f"vérité terrain invalide : {row}")
        result.append({**row, "file": file})
    return result


def score(smells: list[dict[str, Any]], intervals: dict[str, list[tuple[int, int]]],
          original: dict[str, Any], candidate: dict[str, Any],
          solution: dict[str, Any]) -> dict[str, Any]:
    regression = None
    if original:
        regression = not candidate or candidate["checksum"] != original["checksum"]
    reference_valid = bool(original and solution and original["checksum"] == solution["checksum"])
    valid_solution = solution if reference_valid else {}
    metrics = {name: metric_delta(name, original, candidate, valid_solution, regression is False)
               for name in METRICS}
    out = []
    for item in smells:
        line = item["line"]
        touched = any(start <= line + 3 and end >= line - 3
                      for start, end in intervals.get(item["file"], ()))
        before, after = (measured(data, item["metric"]) for data in (original, candidate))
        improved = before is not None and after is not None and after < before
        if touched:
            status = "fixed" if improved and regression is False else "touched"
        else:
            status = "untouched"
        out.append({**item, "status": status, "metric_before": before, "metric_after": after})
    return {"functional_regression": regression, "solution_checksum_equal": (
        reference_valid if original and solution else None), "metrics": metrics, "smells": out}
