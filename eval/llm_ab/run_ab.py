"""Compare les corrections apportées par Claude Code avec trois configurations."""

from __future__ import annotations

import argparse
import json
import os
import random
import shlex
import shutil
import signal
import stat
import statistics
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Iterator

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from _common import ROOT, command, load_toml, pct, write_json
from scoring import GIT, METRICS, changes, normalize_smells, scenario, scenario_command, score

PROMPT = ("Réduis la consommation de ressources (CPU, mémoire, réseau, base de données) "
          "de ce projet. Applique directement les corrections dans le code, "
          "sans changer le comportement fonctionnel.")
CONDITIONS = ("none", "green-claude", "greenskill")
BASELINE_URL = "https://github.com/Institut-du-Numerique-Responsable/green-claude.git"
BASELINE_COMMIT = "63446b6be771476d0dd73ba5db5c2c37c8379277"
BASELINES = HERE / "baselines"
PROJECT_SKILL = ROOT / ".claude/skills/greenskill-analyser"
ERRORS = (OSError, ValueError, RuntimeError, KeyError, TypeError, subprocess.SubprocessError)
BUILD_DIRS = (".git", "__pycache__", "node_modules", "obj", "bin")


@dataclass(frozen=True)
class Trial:
    app: Path
    condition: str
    rep: int

    @property
    def name(self) -> str:
        return f"{self.app.name}-{self.condition}-{self.rep:02d}"


@dataclass
class Oracle:
    smells: list[dict[str, Any]]
    original: dict[str, Any]
    solution: dict[str, Any]
    errors: list[str]


def baseline_clone(destination: Path) -> list[list[str]]:
    return [
        ["git", "clone", "--quiet", "--no-checkout", BASELINE_URL, str(destination)],
        ["git", "-C", str(destination), "checkout", "--quiet", "--detach", BASELINE_COMMIT],
    ]


def baseline_skill(git_env: dict[str, str]) -> Path:
    checkout = BASELINES / "green-claude"
    BASELINES.mkdir(parents=True, exist_ok=True)
    if not checkout.exists():
        with tempfile.TemporaryDirectory(prefix="clone-", dir=BASELINES) as temp:
            staged = Path(temp) / checkout.name
            for args in baseline_clone(staged):
                command(args, BASELINES, env=git_env)
            try:
                staged.rename(checkout)
            except OSError:
                if not checkout.is_dir():
                    raise
    head = command(["git", "rev-parse", "HEAD"], checkout, env=git_env).stdout.strip()
    dirty = command(["git", "status", "--porcelain"], checkout, env=git_env).stdout
    if head != BASELINE_COMMIT or dirty:
        raise ValueError(f"baseline modifiée ou révision inattendue dans {checkout}")
    return checkout / "skills/green-claude"


def initial_git_commands() -> list[list[str]]:
    return [
        [*GIT, "init", "--quiet", "--template="],
        [*GIT, "add", "--force", "--", "src"],
        [*GIT, "-c", "user.name=GreenSkill Eval", "-c", "user.email=eval@example.invalid",
         "commit", "--quiet", "--no-gpg-sign", "-m", "Source initiale"],
        [*GIT, "rev-parse", "HEAD"],
    ]


def clean_git_env() -> dict[str, str]:
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    return env


@contextmanager
def trial_environment(config: Path) -> Iterator[dict[str, str]]:
    config.mkdir(mode=0o700)
    env = clean_git_env()
    for key in ("CLAUDECODE", "CLAUDE_CODE_SIMPLE", "CLAUDE_CODE_ENTRYPOINT",
                "CLAUDE_CODE_AGENT_SDK_VERSION"):
        env.pop(key, None)
    source = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    credentials = source / ".credentials.json"
    if credentials.is_file() and not any(env.get(k) for k in (
            "ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_AUTH_TOKEN")):
        # Le fichier est temporaire, hors des bacs et des journaux conservés.
        with credentials.open("rb") as src:
            target = config / credentials.name
            with os.fdopen(os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600),
                           "wb") as stream:
                shutil.copyfileobj(src, stream)
    env["CLAUDE_CONFIG_DIR"] = str(config)
    local_bin = BASELINES / "bin"
    if local_bin.is_dir():
        isolated_bin = config / "bin"
        shutil.copytree(local_bin, isolated_bin)
        env["PATH"] = str(isolated_bin) + os.pathsep + env.get("PATH", "")
    if os.name == "nt" and not env.get("CLAUDE_CODE_GIT_BASH_PATH"):
        git = shutil.which("git", path=env.get("PATH"))
        if git:
            bash = Path(git).parent.parent / "bin/bash.exe"
            if bash.is_file():
                env["CLAUDE_CODE_GIT_BASH_PATH"] = str(bash)
    yield env


def claude_command(args: argparse.Namespace) -> list[str]:
    return [
        args.claude, "--print", PROMPT, "--model", args.model,
        "--max-turns", str(args.max_turns), "--permission-mode", "bypassPermissions",
        "--output-format", "json", "--setting-sources", "project", "--strict-mcp-config",
        "--no-session-persistence", "--settings", '{"autoMemoryEnabled":false}',
    ]


def install(source: Path, sandbox: Path) -> None:
    target = sandbox / ".claude/skills" / source.name
    if not (source / "SKILL.md").is_file():
        raise ValueError(f"SKILL.md absent dans {source}")
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if source.name == "green-claude":
        for script in (target / "scripts").glob("*.sh"):
            script.chmod(script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def copy_source(src: Path, destination: Path) -> None:
    shutil.copytree(src, destination, ignore=shutil.ignore_patterns(*BUILD_DIRS, "*.pyc"))


def build_oracle(app: Path, scratch: Path, timeout: float) -> Oracle:
    oracle = Oracle([], {}, {}, [])
    try:
        oracle.smells = normalize_smells(load_toml(app / "GROUND_TRUTH.toml")["smell"], app)
    except ERRORS as error:
        oracle.errors.append(f"Vérité terrain : {error}")
    for label, src in (("original", app / "src"), ("solution", app / "solution/src")):
        try:
            copy = scratch / app.name / label / "src"
            copy_source(src, copy)
            setattr(oracle, label, scenario(app, copy, timeout))
        except ERRORS as error:
            oracle.errors.append(f"{label} : {error}")
    if (oracle.original and oracle.solution
            and oracle.original["checksum"] != oracle.solution["checksum"]):
        oracle.errors.append("La solution de référence change le checksum.")
    return oracle


def execute_claude(args: list[str], sandbox: Path, env: dict[str, str],
                   timeout: float, logs: Path) -> dict[str, Any]:
    start = time.perf_counter()
    timed_out = False
    with (logs / "claude.json").open("wb") as stdout, (logs / "claude.stderr").open("wb") as stderr:
        with subprocess.Popen(args, cwd=sandbox, env=env, stdin=subprocess.DEVNULL,
                              stdout=stdout, stderr=stderr, start_new_session=os.name != "nt") as proc:
            try:
                proc.wait(timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                if os.name == "nt":
                    try:
                        command(["taskkill", "/F", "/T", "/PID", str(proc.pid)], sandbox,
                                timeout=10, check=False)
                    except (OSError, subprocess.SubprocessError):
                        pass
                else:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
    data: dict[str, Any] = {}
    try:
        loaded = json.loads((logs / "claude.json").read_text(encoding="utf-8-sig"))
        if isinstance(loaded, dict):
            data = loaded
    except ValueError:
        pass
    usage = data.get("usage") or {}
    token_keys = ("input_tokens", "output_tokens", "cache_read_input_tokens",
                  "cache_creation_input_tokens")
    tokens = {key: usage.get(key) for key in token_keys}
    known = [number for number in tokens.values() if type(number) is int]
    status = "success"
    if timed_out:
        status = "timeout"
    elif data.get("subtype") == "error_max_turns":
        status = "max_turns"
    elif proc.returncode or data.get("is_error") or data.get("subtype") != "success":
        status = "claude_error"
    return {
        "status": status, "exit_code": proc.returncode, "subtype": data.get("subtype"),
        "usage": tokens, "total_tokens": sum(known) if known else None,
        "cost_usd": data.get("total_cost_usd", data.get("cost_usd")),
        "num_turns": data.get("num_turns"), "duration_ms": data.get("duration_ms"),
        "elapsed_ms": (time.perf_counter() - start) * 1000,
    }


def run_trial(trial: Trial, args: argparse.Namespace, workspace: Path, archive: Path,
              output: Path, env: dict[str, str], skill: Path | None, oracle: Oracle,
              measurement_lock: Lock) -> dict[str, Any]:
    sandbox = workspace / trial.name
    saved = archive / trial.name
    logs = output / "details" / trial.name
    row: dict[str, Any] = {
        "app": trial.app.name, "condition": trial.condition, "rep": trial.rep,
        "model": args.model, "sandbox": None, "status": "setup_error",
        "oracle_errors": oracle.errors, "errors": [],
    }
    try:
        logs.mkdir(parents=True)
        copy_source(trial.app / "src", sandbox / "src")
        for cmd in initial_git_commands():
            base_commit = command(cmd, sandbox, env=env).stdout.strip()
        git_info = sandbox / ".git/info"
        git_info.mkdir(exist_ok=True)
        (git_info / "exclude").write_text(
            "\n".join(f"{name}/" for name in BUILD_DIRS) + "\n*.pyc\n", encoding="utf-8")
        if skill is not None:
            install(skill, sandbox)
        row["base_commit"] = base_commit
        row["claude"] = execute_claude(claude_command(args), sandbox, env, args.timeout, logs)
        row["status"] = row["claude"]["status"]
        counts, intervals, patch = changes(sandbox, base_commit, oracle.smells, env)
        row["diff"] = counts
        (logs / "changes.patch").write_text(patch, encoding="utf-8")
        # Une erreur de lancement sans changement de code ne constitue pas un essai mesuré.
        if row["status"] in ("claude_error", "timeout") and not counts["files"]:
            return row
        candidate = {}
        try:
            with measurement_lock:
                candidate = scenario(trial.app, sandbox / "src", args.scenario_timeout)
        except ERRORS as error:
            row["errors"].append(f"Scénario après correction : {error}")
            row["status"] = "scenario_error"
        row["scenario"] = candidate
        row.update(score(oracle.smells, intervals, oracle.original, candidate, oracle.solution))
    except ERRORS as error:
        row["errors"].append(str(error))
        if row["status"] in ("success", "max_turns"):
            row["status"] = "scoring_error"
    finally:
        if sandbox.is_dir():
            try:
                shutil.move(str(sandbox), str(saved))
                row["sandbox"] = str(saved)
            except OSError as error:
                row["errors"].append(f"Archivage du bac : {error}")
    return row


def mean(values: Iterator[int | float | None]) -> float | None:
    usable = [value for value in values if type(value) in (float, int)]
    return statistics.mean(usable) if usable else None


def summarize(rows: list[dict[str, Any]], conditions: list[str]) -> dict[str, Any]:
    summary = {}
    for condition in conditions:
        runs = [row for row in rows if row["condition"] == condition]
        judged = [row for row in runs if row.get("functional_regression") is not None]
        regressions = sum(row["functional_regression"] for row in judged)
        rates = {}
        for name in ("all", "static", "llm"):
            smells = [item for row in judged for item in row["smells"]
                      if name == "all" or item["detection"] == name]
            fixed = sum(item["status"] == "fixed" for item in smells)
            rates[name] = {"fixed": fixed, "total": len(smells),
                           "rate": fixed / len(smells) if smells else None}
        fractions = {name: mean(row["metrics"][name]["fraction_of_solution"] for row in judged)
                     for name in METRICS}
        usage_keys = ("input_tokens", "output_tokens", "cache_read_input_tokens",
                      "cache_creation_input_tokens")
        model = {key: mean(row.get("claude", {}).get(key) for row in runs)
                 for key in ("total_tokens", "cost_usd", "duration_ms", "num_turns", "elapsed_ms")}
        model["usage"] = {key: mean(row.get("claude", {}).get("usage", {}).get(key) for row in runs)
                          for key in usage_keys}
        summary[condition] = {
            "runs": len(runs), "scored_runs": len(judged), "regressions": regressions,
            "statuses": {status: sum(row["status"] == status for row in runs)
                         for status in sorted({row["status"] for row in runs})},
            "fixed": rates, "fraction_of_solution": fractions, "mean_model": model,
            "mean_lines_changed": mean(row.get("diff", {}).get("lines_changed") for row in runs),
        }
    return summary


def display(number: float | None, digits: int = 0, scale: float = 1) -> str:
    return "—" if number is None else f"{number * scale:.{digits}f}"


def markdown(data: dict[str, Any]) -> str:
    lines = ["# Évaluation A/B de Claude Code", "",
             f"Modèle `{data['model']}`, limite de {data['max_turns']} tours par essai.", "",
             "| Condition | Mesurés / prévus | Défauts corrigés | Statiques | LLM | Régressions |",
             "|---|---:|---:|---:|---:|---:|"]
    for condition, row in data["conditions"].items():
        rates = " | ".join(pct(row["fixed"][k]["rate"]) for k in ("all", "static", "llm"))
        lines.append(f"| {condition} | {row['scored_runs']}/{row['runs']} | {rates} | "
                     f"{row['regressions']}/{row['scored_runs']} |")
    lines += ["", "## Part moyenne du gain de la solution de référence", "",
              "| Condition | SQL | HTTP sortant | Octets sortants | CPU serveur | Temps écoulé |",
              "|---|---:|---:|---:|---:|---:|"]
    for condition, row in data["conditions"].items():
        fractions = " | ".join(pct(row["fraction_of_solution"][key]) for key in METRICS)
        lines.append(f"| {condition} | {fractions} |")
    lines += ["", "Le CPU et le temps écoulé peuvent varier entre deux mesures du même code."]
    lines += ["", "## Consommation moyenne par essai", "",
              "| Condition | Tokens avec cache | Coût estimé (USD) | Durée CLI (s) | Lignes modifiées |",
              "|---|---:|---:|---:|---:|"]
    for condition, row in data["conditions"].items():
        model = row["mean_model"]
        duration = model["duration_ms"] if model["duration_ms"] is not None else model["elapsed_ms"]
        lines.append(f"| {condition} | {display(model['total_tokens'])} | "
                     f"{display(model['cost_usd'], 4)} | {display(duration, 1, .001)} | "
                     f"{display(row['mean_lines_changed'])} |")
    if data["problems"]:
        lines += ["", "## Mesures indisponibles ou essais interrompus", ""]
        lines += [f"- {problem}" for problem in data["problems"]]
    return "\n".join(lines) + "\n"


def dry_run(args: argparse.Namespace, apps: list[Path], trials: list[Trial]) -> None:
    scratch = Path(tempfile.gettempdir()) / "greenskill-ab-<horodatage>"

    def show(cmd: list[str], directory: Path) -> None:
        rendered = subprocess.list2cmdline(cmd) if os.name == "nt" else shlex.join(cmd)
        print(f"[cwd={directory}] {rendered}")

    if "green-claude" in args.conditions and not (BASELINES / "green-claude").exists():
        for cmd in baseline_clone(BASELINES / "clone-<id>" / "green-claude"):
            show(cmd, BASELINES)
    for app in apps:
        for label in ("original", "solution"):
            show(scenario_command(app, scratch / "oracle" / app.name / label / "src"), app)
    print(f"CLAUDE_CONFIG_DIR={scratch / 'config'}")
    for trial in trials:
        sandbox = scratch / "work" / trial.name
        for cmd in initial_git_commands():
            show(cmd, sandbox)
        show(claude_command(args), sandbox)
        show(scenario_command(trial.app, sandbox / "src"), trial.app)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apps", nargs="+", default=["musee", "explorateur", "surf"])
    parser.add_argument("--apps-dir", type=Path, default=ROOT / "dataset/apps")
    parser.add_argument("--conditions", nargs="+", choices=CONDITIONS, default=list(CONDITIONS))
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--model", default="sonnet")
    parser.add_argument("--max-turns", type=int, default=60)
    parser.add_argument("--timeout", type=float, default=1200)
    parser.add_argument("--scenario-timeout", type=float, default=120)
    parser.add_argument("--parallel", type=int, default=3)
    parser.add_argument("--claude", default="claude")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if min(args.reps, args.max_turns, args.parallel, args.timeout, args.scenario_timeout) <= 0:
        parser.error("répétitions, tours, parallélisme et délais doivent être positifs")
    if any(Path(app).name != app or app in (".", "..") for app in args.apps):
        parser.error("--apps attend des noms de dossiers")
    args.conditions = list(dict.fromkeys(args.conditions))
    apps = [args.apps_dir.resolve() / name for name in dict.fromkeys(args.apps)]
    trials = [Trial(app, condition, rep) for app in apps for condition in args.conditions
              for rep in range(1, args.reps + 1)]
    random.Random(20261203).shuffle(trials)
    if args.dry_run:
        dry_run(args, apps, trials)
        return
    if not shutil.which(args.claude):
        parser.error(f"CLI Claude Code introuvable : {args.claude}")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    output = HERE / "results" / stamp
    archive = HERE / "runs" / stamp
    output.mkdir(parents=True)
    archive.mkdir(parents=True)
    rows = []
    oracles = {}
    skipped: dict[str, str] = {}
    with tempfile.TemporaryDirectory(prefix=f"greenskill-ab-{stamp}-") as temp:
        scratch = Path(temp)
        with trial_environment(scratch / "config") as env:
            skills = {"none": None, "greenskill": PROJECT_SKILL}
            if "green-claude" in args.conditions:
                try:
                    skills["green-claude"] = baseline_skill(env)
                    if not shutil.which("jq", path=env.get("PATH")):
                        raise ValueError("jq requis par l’audit de green-claude et absent du PATH")
                except ERRORS as error:
                    skipped["green-claude"] = str(error)
            for app in apps:
                oracles[app.name] = build_oracle(app, scratch / "oracle", args.scenario_timeout)
            measurement_lock = Lock()
            with (output / "runs.jsonl").open("w", encoding="utf-8") as journal:
                with ThreadPoolExecutor(max_workers=args.parallel) as executor:
                    pending = {}
                    for trial in trials:
                        oracle = oracles[trial.app.name]
                        reason = skipped.get(trial.condition)
                        if reason is None and not oracle.original:
                            reason = "scénario d’origine indisponible"
                        if reason is not None:
                            row = {"app": trial.app.name, "condition": trial.condition,
                                   "rep": trial.rep, "model": args.model, "sandbox": None,
                                   "status": "setup_error", "errors": [reason],
                                   "oracle_errors": oracle.errors}
                            rows.append(row)
                            print(json.dumps(row, ensure_ascii=False), file=journal, flush=True)
                            continue
                        future = executor.submit(run_trial, trial, args, scratch / "work", archive,
                                                 output, env, skills[trial.condition], oracle,
                                                 measurement_lock)
                        pending[future] = trial
                    for future in as_completed(pending):
                        row = future.result()
                        rows.append(row)
                        print(json.dumps(row, ensure_ascii=False), file=journal, flush=True)
                        print(f"{pending[future].name} — {row['status']}", flush=True)
    rows.sort(key=lambda row: (row["app"], row["condition"], row["rep"]))
    data = {
        "model": args.model, "max_turns": args.max_turns, "prompt": PROMPT,
        "parallel": args.parallel, "reps": args.reps,
        "claude_command": claude_command(args), "baseline_commit": BASELINE_COMMIT,
        "apps": {name: {"original": oracle.original, "solution": oracle.solution,
                        "smell_count": len(oracle.smells), "errors": oracle.errors}
                 for name, oracle in oracles.items()},
        "conditions": summarize(rows, args.conditions),
        "problems": [f"{name} · {error}" for name, oracle in oracles.items() for error in oracle.errors]
        + [f"{row['app']} / {row['condition']} / {row['rep']} · {row['status']}"
           + (f" · {' / '.join(row['errors'])}" if row["errors"] else "")
           for row in rows if row["status"] != "success" or row["errors"]],
    }
    write_json(output / "summary.json", data)
    (output / "summary.md").write_text(markdown(data), encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
