"""Repeat local application scenarios and report measured medians and estimates."""

from __future__ import annotations

import argparse
import json
import math
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

if __package__:
    from .energy import CpuModel, carbon_g, cpu_model, energy_terms, model_metadata, positive_float
    from .process_metrics import measure_process, median_iqr
else:
    from energy import CpuModel, carbon_g, cpu_model, energy_terms, model_metadata, positive_float
    from process_metrics import measure_process, median_iqr


APPS = Path(__file__).resolve().parents[1] / "dataset" / "apps"
SCENARIO_METRICS = (
    "wall_ms", "server_cpu_ms", "client_cpu_ms", "requests",
    "bytes_out", "bytes_in", "sql_queries", "http_out",
)


def parse_scenario(raw: bytes) -> dict[str, Any]:
    result = json.loads(raw)
    if not isinstance(result, dict):
        raise ValueError("Scenario stdout must be a JSON object")
    if not isinstance(result.get("checksum"), str) or not result["checksum"]:
        raise ValueError("Scenario checksum must be a non-empty string")
    if "peak_commit_mb" not in result:
        raise ValueError("Scenario must report peak_commit_mb (null if unavailable)")
    for metric in (*SCENARIO_METRICS, "peak_commit_mb"):
        value = result.get(metric)
        if metric == "peak_commit_mb" and value is None:
            continue
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError(f"Scenario metric {metric!r} must be a finite non-negative number")
    return result


def benchmark(app: str, src: Path | None, runs: int, timeout: float, model: CpuModel) -> dict[str, Any]:
    scenario = APPS / app / "run_scenario.py"
    record: dict[str, Any] = {
        "app": app, "runs": runs, "samples": [], "energy_model": model_metadata(model),
        "env": {"os": platform.platform(), "cpu": model.cpu},
    }
    if src is not None:
        record["src"] = str(src)
    if not scenario.is_file():
        return {**record, "error": f"No scenario for {app}"}
    command = [sys.executable, str(scenario)]
    if src is not None:
        command.extend(["--src", str(src)])
    samples = record["samples"]
    for run in range(1, runs + 1):
        try:
            # Use process isolation for timeout cleanup. The scenario supplies
            # the metrics and may leave an SDK build helper behind on success.
            process = measure_process(command, scenario.parent, timeout, wait_for_tree=False)
            sample = parse_scenario(process.stdout)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            return {**record, "error": f"Run {run}: {exc}"}
        terms = energy_terms(
            sample["server_cpu_ms"] + sample["client_cpu_ms"], sample["wall_ms"],
            sample["peak_commit_mb"], model.watts_per_core, sample["bytes_in"] + sample["bytes_out"],
        )
        samples.append({**sample, "energy_terms_j": terms, "energy_j": sum(terms.values())})
    for metric in (*SCENARIO_METRICS, "energy_j"):
        record[metric], record[f"{metric}_iqr"] = median_iqr([sample[metric] for sample in samples])
    peaks = [sample["peak_commit_mb"] for sample in samples]
    record["peak_commit_mb"], record["peak_commit_mb_iqr"] = (
        (None, None) if None in peaks else median_iqr(peaks)
    )
    record["energy_terms_j"] = {
        term: median_iqr([sample["energy_terms_j"][term] for sample in samples])[0]
        for term in samples[0]["energy_terms_j"]
    }
    checksums = {sample["checksum"] for sample in samples}
    record["checksum_equal"] = len(checksums) == 1
    record["checksum"] = samples[0]["checksum"] if record["checksum_equal"] else None
    record["gco2e"] = carbon_g(record["energy_j"])
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apps", nargs="*", metavar="APP", help="application names (default: all available scenarios)")
    parser.add_argument("--src", type=Path, help="forward an alternate source directory to one application scenario")
    parser.add_argument("--runs", type=int, default=3, help="scenario repetitions (default: 3)")
    parser.add_argument("--timeout", type=positive_float, default=120.0, help="timeout per scenario in seconds")
    parser.add_argument("--watts-per-core", type=positive_float, help="override estimated watts per logical core")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    if any(app in {".", ".."} or "/" in app or "\\" in app or ":" in app for app in args.apps):
        parser.error("APP must be an application directory name")
    apps = args.apps or sorted(path.parent.name for path in APPS.glob("*/run_scenario.py"))
    if args.src is not None and len(apps) != 1:
        parser.error("--src requires exactly one application")
    src = args.src.resolve() if args.src is not None else None
    model = cpu_model(args.watts_per_core) if apps else None
    records = [benchmark(app, src, args.runs, args.timeout, model) for app in apps] if model else []
    if not records:
        print("No application scenarios available.", file=sys.stderr)
    print(json.dumps(records, ensure_ascii=True, indent=2, allow_nan=False))
    return int(any("error" in record or not record["checksum_equal"] for record in records))


if __name__ == "__main__":
    raise SystemExit(main())
