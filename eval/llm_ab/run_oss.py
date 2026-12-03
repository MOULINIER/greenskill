"""Token cost vs measured gain on real open-source projects.

For each (repo, condition, rep): copy the pristine repo from eval/heldout/repos, measure it
(eval/oss/measure.py, which also installs dependencies), run Claude headless with the same
prompt and sandbox as the A/B harness, measure again, and keep tokens, cost, diff and both
measurements. Conditions: ``none`` (no skill) and ``greenskill`` (skill copied into the
project's .claude/skills, frozen at tag greenskill-v1.1).

Usage:
  py eval/llm_ab/run_oss.py OUT_DIR --repos A B C --reps 2 [--conditions none greenskill]
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import run_ab

ROOT = Path(__file__).resolve().parents[2]
REPOS = ROOT / "eval/heldout/repos"
SKILL = ROOT / ".claude/skills/greenskill-analyser"
MEASURE = ROOT / "eval/oss/measure.py"
IGNORED = ["node_modules/", "dist/", "build/", "bin/", "obj/", "target/", ".greenskill/",
           ".claude/", ".vite/", ".angular/", "*.log"]


def git(work: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=work, env=run_ab.clean_git_env(),
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def measure(repo: str, work: Path, out: Path) -> dict:
    proc = subprocess.run([sys.executable, str(MEASURE), repo, str(work), "-o", str(out)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=1800)
    (out.with_suffix(".log")).write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    return {"rc": proc.returncode, "file": out.name}


def trial(repo: str, condition: str, rep: int, out: Path, args: argparse.Namespace) -> dict:
    base = out / f"{repo}-{condition}-{rep}"
    if base.exists():
        shutil.rmtree(base)
    work = base / "work"
    shutil.copytree(REPOS / repo, work, ignore=shutil.ignore_patterns(".git", "node_modules"))
    row: dict = {"repo": repo, "condition": condition, "rep": rep}
    row["measure_before"] = measure(repo, work, base / "before.json")
    git(work, "init", "-q")
    (work / ".git/info/exclude").write_text("\n".join(IGNORED) + "\n", encoding="utf-8")
    git(work, "add", "-A")
    git(work, "-c", "user.name=eval", "-c", "user.email=eval@localhost", "commit", "-qm", "base")
    if condition == "greenskill":
        run_ab.install(SKILL, work)
    cmd = run_ab.claude_command(args)
    started = time.time()
    with run_ab.trial_environment(base / "config") as env:
        try:
            proc = subprocess.run(cmd, cwd=work, env=env, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=args.timeout)
            stdout, stderr, rc = proc.stdout, proc.stderr, proc.returncode
        except subprocess.TimeoutExpired as error:
            stdout, stderr, rc = error.stdout or "", "timeout", -1
    shutil.rmtree(base / "config", ignore_errors=True)
    row["wall_s"] = round(time.time() - started, 1)
    row["rc"] = rc
    (base / "stderr.txt").write_text(stderr or "", encoding="utf-8")
    try:
        data = json.loads(stdout)
    except ValueError:
        data = {}
        (base / "stdout.txt").write_text(stdout or "", encoding="utf-8")
    usage = data.get("usage") or {}
    row.update(num_turns=data.get("num_turns"), cost_usd=data.get("total_cost_usd"),
               duration_ms=data.get("duration_ms"), is_error=data.get("is_error"),
               subtype=data.get("subtype"),
               tokens={k: usage.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                                     "cache_read_input_tokens", "output_tokens")})
    row["tokens_total"] = sum(row["tokens"].values())
    (base / "report.md").write_text(data.get("result") or "", encoding="utf-8")
    diff = git(work, "diff", "--", ".").stdout
    (base / "diff.patch").write_text(diff, encoding="utf-8")
    row["diff_stat"] = git(work, "diff", "--shortstat", "--", ".").stdout.strip()
    row["untracked"] = [line for line in git(work, "status", "--porcelain").stdout.splitlines()
                        if line.startswith("??")]
    row["measure_after"] = measure(repo, work, base / "after.json")
    (base / "run.json").write_text(json.dumps(row, indent=2, ensure_ascii=False), encoding="utf-8")
    return row


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--repos", nargs="+", required=True)
    parser.add_argument("--conditions", nargs="+", default=["none", "greenskill"])
    parser.add_argument("--reps", type=int, default=2)
    parser.add_argument("--model", default="sonnet")
    parser.add_argument("--max-turns", type=int, default=40)
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--claude", default=shutil.which("claude") or "claude")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    meta = {"skill_tag": "greenskill-v1.1",
            "skill_commit": git(ROOT, "rev-list", "-n1", "greenskill-v1.1").stdout.strip(),
            "measure_commit": git(ROOT, "log", "-n1", "--format=%H", "--", "eval/oss").stdout.strip(),
            "prompt": run_ab.PROMPT, "model": args.model, "max_turns": args.max_turns}
    (args.out / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    with (args.out / "runs.jsonl").open("a", encoding="utf-8") as log:
        for rep in range(1, args.reps + 1):
            for repo in args.repos:
                for condition in args.conditions:
                    row = trial(repo, condition, rep, args.out, args)
                    print(json.dumps(row, ensure_ascii=False), file=log, flush=True)
                    print(repo, condition, rep, row.get("tokens_total"), row.get("cost_usd"), flush=True)


if __name__ == "__main__":
    main()
