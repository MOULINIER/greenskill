"""Build and benchmark the runnable GreenSkill dataset cases (Python 3.11+)."""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import platform
import shutil
import subprocess
import sys
import tomllib
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if __package__:
    from .energy import carbon_g, cpu_model, energy_terms, model_metadata, positive_float
    from .process_metrics import MEMORY_METRIC, measure_process, median_iqr
else:
    from energy import carbon_g, cpu_model, energy_terms, model_metadata, positive_float
    from process_metrics import MEMORY_METRIC, measure_process, median_iqr


BENCH = Path(__file__).resolve().parent
CASES = BENCH.parent / "dataset" / "cases"
EXTENSIONS = {
    "python": ("py",), "javascript": ("js", "mjs", "cjs"),
    "typescript": ("ts", "mts", "cts"), "java": ("java",), "csharp": ("cs",),
    "go": ("go",), "rust": ("rs",), "c": ("c",), "cpp": ("cpp",),
}
C_COMPILERS = {"c": (("gcc", "clang"), "-std=c17"), "cpp": (("g++", "clang++"), "-std=c++20")}
RUNTIME_VERSION = {
    "python": [sys.executable, "--version"], "javascript": ["node", "--version"],
    "typescript": ["node", "--version"], "java": ["java", "--version"],
    "csharp": ["dotnet", "--version"], "go": ["go", "version"], "rust": ["rustc", "--version"],
}
STARTUP_SOURCE = {
    "python": ("empty.py", ""),
    "javascript": ("empty.js", ""),
    "typescript": ("empty.ts", ""),
    "java": ("Empty.java", "public class Empty { public static void main(String[] args) {} }\n"),
    "csharp": ("empty.cs", "return;\n"),
    "go": ("empty.go", "package main\nfunc main() {}\n"),
    "rust": ("empty.rs", "fn main() {}\n"),
    "c": ("empty.c", "int main(void) { return 0; }\n"),
    "cpp": ("empty.cpp", "int main() { return 0; }\n"),
}
MEASUREMENT_ERRORS = (OSError, RuntimeError, subprocess.SubprocessError, ValueError)


def build_command(command: list[str], cwd: Path) -> str:
    result = subprocess.run(
        command, cwd=cwd, capture_output=True, text=True, errors="replace", timeout=180,
    )
    output = (result.stdout + result.stderr).strip()
    if result.returncode:
        raise RuntimeError(f"{command[0]} exited {result.returncode}: {output[-1800:]}")
    return output


def c_compiler(lang: str) -> str:
    candidates, _ = C_COMPILERS[lang]
    for candidate in candidates:
        if compiler := shutil.which(candidate):
            return compiler
    raise FileNotFoundError(" or ".join(candidates))


def net_command(source: Path, out: Path, exclude: Path | None) -> list[str]:
    output = out / "bin"
    command = [
        "dotnet", "build", "-c", "Release", str(source), "-o", str(output),
        "--artifacts-path", str(out / "artifacts"),
    ]
    if source.suffix == ".cs":
        # File-based apps default to AOT for publishing, which can restore
        # native runtime/compiler packs even for an ordinary SDK build.
        command.extend(["-p:PublishAot=false", "--no-self-contained"])
    if exclude is not None:
        # A project shared by the variants can glob both files. Exclude the
        # other entry point at compile time without editing the project.
        from xml.sax.saxutils import quoteattr

        targets = out / "variant.targets"
        targets.write_text(
            '<Project><Target Name="GreenBenchSelectVariant" BeforeTargets="CoreCompile">'
            f'<ItemGroup><Compile Remove={quoteattr(exclude.name)} /></ItemGroup>'
            '</Target></Project>\n', encoding="utf-8",
        )
        command.append(f"-p:CustomAfterMicrosoftCommonTargets={targets}")
    build_command(command, source.parent)
    configs = sorted(output.glob("*.runtimeconfig.json"))
    if len(configs) != 1:
        raise RuntimeError(f"Expected one runnable .NET build in {output}, found {len(configs)}")
    name = configs[0].name.removesuffix(".runtimeconfig.json")
    executable = output / (name + (".exe" if os.name == "nt" else ""))
    return [str(executable)] if executable.is_file() else ["dotnet", str(output / f"{name}.dll")]


def launch_command(lang: str, source: Path, out: Path, exclude: Path | None = None) -> list[str]:
    out.mkdir(parents=True, exist_ok=True)
    if lang == "python":
        return [sys.executable, str(source)]
    if lang in {"javascript", "typescript"}:
        return ["node", str(source)]
    if lang == "java":
        build_command(["javac", "-d", str(out), str(source)], source.parent)
        return ["java", "-cp", str(out), source.stem]
    if lang == "csharp":
        return net_command(source, out, exclude)
    executable = out / ("case.exe" if os.name == "nt" else "case")
    if lang == "go":
        command = ["go", "build", "-o", str(executable), str(source)]
    elif lang in C_COMPILERS:
        command = [c_compiler(lang), "-O2", C_COMPILERS[lang][1], "-o", str(executable), str(source)]
    else:
        command = ["rustc", "-O", "--edition=2021", "-o", str(executable), str(source)]
    build_command(command, source.parent)
    return [str(executable)]


def variant_source(case_dir: Path, lang: str, variant: str) -> tuple[Path, Path | None]:
    if lang == "csharp":
        own_projects = sorted((case_dir / variant).glob("*.csproj"))
        projects = sorted(case_dir.glob("*.csproj"))
        matches = [p for p in projects if p.stem.lower() == variant]
        if own_projects or matches:
            choices = own_projects or matches
            if len(choices) != 1:
                raise ValueError(f"Ambiguous {variant} .csproj in {case_dir}")
            other = case_dir / ("good.cs" if variant == "bad" else "bad.cs")
            return choices[0], other if choices[0].parent == case_dir and other.is_file() else None
        if len(projects) == 1:
            file = case_dir / f"{variant}.cs"
            other = case_dir / ("good.cs" if variant == "bad" else "bad.cs")
            if file.is_file() and other.is_file():
                return projects[0], other
        if projects:
            raise ValueError(f"Cannot resolve {variant} entry point for .NET project in {case_dir}")
    stem = variant.capitalize() if lang == "java" else variant
    for extension in EXTENSIONS[lang]:
        path = case_dir / f"{stem}.{extension}"
        if path.is_file():
            return path, None
    raise FileNotFoundError(f"No {variant} source for {lang}")


def startup_baseline(lang: str, out: Path, runs: int) -> dict[str, Any]:
    out.mkdir(parents=True, exist_ok=True)
    name, contents = STARTUP_SOURCE[lang]
    source = out / name
    source.write_text(contents, encoding="utf-8")
    command = launch_command(lang, source, out / "compiled")
    version_cmd = [c_compiler(lang), "--version"] if lang in C_COMPILERS else RUNTIME_VERSION[lang]
    version = build_command(version_cmd, out).partition("\n")[0] or lang
    samples = [measure_process(command, out, 10) for _ in range(runs)]
    metrics = {
        "cpu_ms": [sample.cpu_ms for sample in samples],
        "wall_ms": [sample.wall_ms for sample in samples],
        MEMORY_METRIC: [sample.peak_mb for sample in samples],
    }
    return {
        **aggregate(metrics), "runtime": version, "runs": runs, "samples": metrics,
    }


def aggregate(metrics: dict[str, list[float]]) -> dict[str, float]:
    stats = {}
    for key, values in metrics.items():
        median, iqr = median_iqr(values)
        stats[key] = median
        stats[f"{key}_iqr"] = iqr
    return stats


def parse_case_output(stdout: bytes) -> tuple[str, int]:
    lines = stdout.decode("utf-8").splitlines()
    if len(lines) == 2 and lines[0].startswith("checksum=") and lines[1].startswith("kernel_ns="):
        checksum = lines[0].removeprefix("checksum=")
        kernel = lines[1].removeprefix("kernel_ns=")
        if checksum and kernel.isascii() and kernel.isdecimal():
            return checksum, int(kernel)
    raise ValueError("Expected exactly checksum=<value> and kernel_ns=<non-negative integer>")


def measure_pair(
    commands: dict[str, list[str]], cwd: Path, n: int, runs: int, timeout: float,
    baseline_cpu_ms: float, watts_per_core: float,
) -> dict[str, Any]:
    samples: dict[str, list[dict[str, Any]]] = {"bad": [], "good": []}
    for run in range(1, runs + 1):
        for variant, command in commands.items():
            try:
                process = measure_process([*command, str(n)], cwd, timeout)
                checksum, kernel_ns = parse_case_output(process.stdout)
                corrected = max(0.0, process.cpu_ms - baseline_cpu_ms)
                terms = energy_terms(corrected, process.wall_ms, process.peak_mb, watts_per_core)
                samples[variant].append({
                    "checksum": checksum, "kernel_ns": kernel_ns, "wall_ms": process.wall_ms,
                    "cpu_ms": process.cpu_ms, "cpu_ms_adjusted": corrected, MEMORY_METRIC: process.peak_mb,
                    "energy_j": sum(terms.values()),
                })
            except subprocess.TimeoutExpired as exc:
                return {"error": f"{variant} run {run}: timed out after {exc.timeout:g} s", "samples": samples}
            except MEASUREMENT_ERRORS as exc:
                return {"error": f"{variant} run {run}: {exc}", "samples": samples}
    result: dict[str, Any] = {}
    for variant, variant_samples in samples.items():
        values = {key: [sample[key] for sample in variant_samples] for key in variant_samples[0] if key != "checksum"}
        stats = aggregate(values)
        stats["kernel_ns_med"] = stats.pop("kernel_ns")
        # Keep the contract field null on POSIX and identify the actual memory metric.
        stats.setdefault("peak_commit_mb", None)
        result[variant] = {**stats, "samples": variant_samples}
    bad, good = result["bad"], result["good"]
    checksum_equal = len({sample["checksum"] for group in samples.values() for sample in group}) == 1
    energy = {variant: result[variant]["energy_j"] for variant in samples}
    saved = energy["bad"] - energy["good"] if checksum_equal else None
    return {
        **result,
        "speedup": ratio(bad["kernel_ns_med"], good["kernel_ns_med"]) if checksum_equal else None,
        "cpu_ratio": ratio(bad["cpu_ms"], good["cpu_ms"]) if checksum_equal else None,
        "cpu_adjusted_ratio": ratio(bad["cpu_ms_adjusted"], good["cpu_ms_adjusted"]) if checksum_equal else None,
        "memory_ratio": ratio(bad[MEMORY_METRIC], good[MEMORY_METRIC]) if checksum_equal else None,
        "checksum_equal": checksum_equal,
        "energy_j": energy,
        "energy_saved_j": saved,
        "gco2e": carbon_g(saved) if saved is not None else None,
        "gco2e_per_variant": {key: carbon_g(value) for key, value in energy.items()},
    }


def ratio(before: float, after: float) -> float | None:
    return before / after if after > 0 else None


def matches(patterns: list[str], *names: str) -> bool:
    return not patterns or any(fnmatch.fnmatchcase(name, pattern) for name in names for pattern in patterns)


def discover(args: argparse.Namespace) -> Iterator[tuple[Path, dict[str, Any]]]:
    for manifest in sorted(CASES.rglob("case.toml")):
        relative = manifest.parent.relative_to(CASES)
        if not matches(args.case, relative.as_posix(), relative.name):
            continue
        try:
            with manifest.open("rb") as file:
                data = tomllib.load(file)
        except (OSError, ValueError) as exc:
            if matches(args.lang, relative.parts[0]) and matches(args.rule, relative.name.split("-")[0]):
                yield manifest.parent, {"error": f"case.toml: {exc}"}
            continue
        if data.get("runnable") is True and matches(args.lang, str(data.get("language"))):
            if matches(args.rule, str(data.get("rule"))):
                yield manifest.parent, data


def md_value(value: float | None, divisor: float = 1, suffix: str = "") -> str:
    return "-" if value is None else f"{value / divisor:.4g}{suffix}"


def markdown(records: list[dict[str, Any]], timestamp: str) -> str:
    lines = [
        "# GreenSkill · micro-cas",
        "",
        f"Campagne {timestamp}. Médianes du noyau en ms. Énergie estimée à ±50 %.",
        f"Mémoire {MEMORY_METRIC} en Mio. Le drapeau mythe provient du manifeste.",
        "",
        "| Cas | N | Bad (ms) | Good (ms) | Accélération | Ratio mémoire | Gain estimé (J) | Checksum | Mythe |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    errors = []
    for record in records:
        case = record["case"].replace("|", "\\|")
        n = record.get("n") if record.get("n") is not None else "-"
        myth = "oui" if record.get("myth") else "non"
        if "error" in record:
            lines.append(f"| {case} | {n} | - | - | - | - | - | erreur | {myth} |")
            detail = " ".join(record["error"].split())
            errors.append(f"- {case} (N={n}) - {detail}")
            continue
        bad = md_value(record["bad"]["kernel_ns_med"], 1e6)
        good = md_value(record["good"]["kernel_ns_med"], 1e6)
        speedup = md_value(record["speedup"], suffix="×")
        memory = md_value(record["memory_ratio"], suffix="×")
        energy = md_value(record["energy_saved_j"])
        equality = "OK" if record["checksum_equal"] else "différent"
        lines.append(f"| {case} | {n} | {bad} | {good} | {speedup} | {memory} | {energy} | {equality} | {myth} |")
    if errors:
        lines.extend(["", "## Erreurs", "", *errors])
    return "\n".join(lines) + "\n"


def run(args: argparse.Namespace) -> int:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    build_dir = BENCH / ".build" / timestamp
    model = cpu_model(args.watts_per_core)
    env = {"os": platform.platform(), "cpu": model.cpu, "memory_metric": MEMORY_METRIC}
    energy_model = model_metadata(model)
    baselines: dict[str, dict[str, Any]] = {}
    records: list[dict[str, Any]] = []
    for case_dir, data in discover(args):
        case = case_dir.relative_to(CASES).as_posix()
        lang = str(data.get("language", ""))
        sizes = data.get("bench_n")
        info = {
            "case": case, "rule": str(data.get("rule", "")), "language": lang, "myth": data.get("myth") is True,
            "note": str(data.get("note", "")), "runs": args.runs, "energy_model": energy_model,
        }
        try:
            if "error" in data:
                raise ValueError(data["error"])
            if lang not in EXTENSIONS:
                raise ValueError(f"Unsupported runnable language {lang!r}")
            if not isinstance(sizes, list) or not sizes or any(type(n) is not int or n < 0 for n in sizes):
                raise ValueError("bench_n must contain non-negative integers")
            timeout = positive_float(str(data.get("timeout_s", 10)))
            if lang not in baselines:
                try:
                    baselines[lang] = startup_baseline(lang, build_dir / "_startup" / lang, args.runs)
                except MEASUREMENT_ERRORS as exc:
                    baselines[lang] = {"error": f"Startup calibration failed: {exc}"}
            baseline = baselines[lang]
            if "error" in baseline:
                raise RuntimeError(baseline["error"])
            info.update(startup=baseline, env={**env, "runtime": baseline["runtime"]})
            commands = {}
            for variant in ("bad", "good"):
                source, exclude = variant_source(case_dir, lang, variant)
                commands[variant] = launch_command(lang, source, build_dir / case / variant, exclude)
        except (*MEASUREMENT_ERRORS, argparse.ArgumentTypeError) as exc:
            failed_sizes = [n for n in sizes if type(n) is int] if isinstance(sizes, list) else []
            for n in failed_sizes or [None]:
                records.append({**info, "env": info.get("env", env), "n": n, "error": str(exc)})
            print(f"{case}: {exc}", file=sys.stderr, flush=True)
            continue
        for n in sizes:
            result = measure_pair(commands, case_dir, n, args.runs, timeout, baseline["cpu_ms"], model.watts_per_core)
            records.append({**info, "n": n, **result})
            status = result.get("error") or ("OK" if result["checksum_equal"] else "checksum mismatch")
            print(f"{case} N={n}: {status}", file=sys.stderr, flush=True)
    if not records:
        print("No matching runnable cases.", file=sys.stderr)
        return 2
    results_dir = BENCH / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(records, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    archive = results_dir / f"{timestamp}.json"
    archive.write_text(payload, encoding="utf-8")
    for name, contents in (("latest.json", payload), ("latest.md", markdown(records, timestamp))):
        pending = results_dir / f".{timestamp}-{name}"
        pending.write_text(contents, encoding="utf-8")
        pending.replace(results_dir / name)
    print(archive)
    return int(any("error" in record or not record["checksum_equal"] for record in records))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lang", action="append", default=[], metavar="GLOB", help="language filter (repeatable)")
    parser.add_argument("--rule", action="append", default=[], metavar="GLOB", help="rule filter (repeatable)")
    parser.add_argument("--case", action="append", default=[], metavar="GLOB", help="case ID or basename filter (repeatable)")
    parser.add_argument("--runs", type=int, default=5, help="process executions per variant (at least 5)")
    parser.add_argument("--watts-per-core", type=positive_float, help="override estimated watts per logical core")
    args = parser.parse_args()
    if args.runs < 5:
        parser.error("--runs must be at least 5")
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
