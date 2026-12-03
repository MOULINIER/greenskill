#!/usr/bin/env python3
"""Validate the GreenSkill dataset against docs/contracts.md (§4, §5).

Usage:
    py tools/validate_dataset.py                 # everything (runs programs)
    py tools/validate_dataset.py dataset/cases/python --no-run
    py tools/validate_dataset.py dataset/apps/musee

Exit code 0 = valid, 1 = errors. Stdlib only.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "dataset"

EXT = {
    "python": ".py", "javascript": ".js", "typescript": ".ts", "java": ".java",
    "csharp": ".cs", "go": ".go", "rust": ".rs", "php": ".php", "sql": ".sql",
    "html": ".html", "css": ".css", "dockerfile": "", "c": ".c", "cpp": ".cpp",
}
RUNNABLE = {"python", "javascript", "typescript", "java", "csharp", "go", "rust", "c", "cpp"}
NATIVE_COMPILERS = {
    "c": (("gcc", "clang"), "-std=c17"),
    "cpp": (("g++", "clang++"), "-std=c++20"),
    "rust": (("rustc",), "--edition=2021"),
}
CATEGORIES = {"cpu", "memory", "io", "network", "db", "frontend", "idle", "infra", "ai"}
RULE_RE = re.compile(r"^GS\d{3}$")
DIR_RE = re.compile(r"^(GS\d{3})-[a-z0-9][a-z0-9-]*$")
HINT_RE = re.compile(
    r"\b(bad|good|n\s*\+\s*1|smell\w*|anti-?pattern\w*|slow\w*|inefficien\w*|optimi[sz]\w*|"
    r"fixme|fixed|greenskill|GS\d{3}|wasteful|expensive|naive\w*|quadratic|o\(n\^?2\)|o\(n²\))\b",
    re.IGNORECASE,
)
CHECKSUM_RE = re.compile(r"^checksum=([0-9a-fA-F]+)$")
KERNEL_RE = re.compile(r"^kernel_ns=(\d+)$")


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.ok = 0

    def err(self, where: Path | str, msg: str) -> None:
        self.errors.append(f"ERROR {rel(where)}: {msg}")

    def warn(self, where: Path | str, msg: str) -> None:
        self.warnings.append(f"WARN  {rel(where)}: {msg}")


def rel(p: Path | str) -> str:
    try:
        return Path(p).resolve().relative_to(ROOT).as_posix()
    except Exception:
        return str(p)


def load_toml(path: Path, rep: Report) -> dict | None:
    try:
        with open(path, "rb") as fh:
            return tomllib.load(fh)
    except FileNotFoundError:
        rep.err(path, "missing")
    except tomllib.TOMLDecodeError as exc:
        rep.err(path, f"invalid TOML: {exc}")
    return None


def read_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def check_hints(path: Path, rep: Report) -> None:
    for i, line in enumerate(read_lines(path), 1):
        for m in HINT_RE.finditer(line):
            # Java cases must name their classes Bad/Good (contracts §4): allowed exception.
            if path.suffix == ".java" and m.group(0) in ("Bad", "Good"):
                continue
            rep.err(path, f"line {i}: hint word '{m.group(0)}' is forbidden (contracts §4): {line.strip()[:90]}")
            break


def code_file(case_dir: Path, lang: str, stem: str) -> Path:
    if lang == "java":
        return case_dir / f"{stem.capitalize()}.java"
    if lang == "dockerfile":
        return case_dir / f"{stem}.Dockerfile"
    return case_dir / f"{stem}{EXT[lang]}"


# --------------------------------------------------------------------------- running
def run_program(path: Path, lang: str, n: int, timeout: float, rep: Report) -> tuple[str, int] | None:
    tmp = Path(tempfile.mkdtemp(prefix="gsval-"))
    try:
        if lang == "python":
            cmd = [sys.executable, str(path), str(n)]
        elif lang in ("javascript", "typescript"):
            cmd = ["node", str(path), str(n)]
        elif lang == "java":
            cmd = ["java", str(path), str(n)]
        elif lang == "csharp":
            # file-based app: copy alone into a temp dir to avoid sibling .cs interference
            dst = tmp / path.name
            shutil.copy(path, dst)
            cmd = ["dotnet", "run", str(dst), "--", str(n)]
            timeout = max(timeout, 120)
        elif lang == "go":
            dst = tmp / path.name
            shutil.copy(path, dst)
            cmd = ["go", "run", str(dst), str(n)]
            timeout = max(timeout, 120)
        elif lang in NATIVE_COMPILERS:
            exe = tmp / ("prog.exe" if os.name == "nt" else "prog")
            compilers, standard = NATIVE_COMPILERS[lang]
            compiler = next((found for name in compilers if (found := shutil.which(name))), None)
            if compiler is None:
                rep.warn(path, f"compiler not found ({' / '.join(compilers)}); skipped run")
                return None
            flags = [standard, "-O" if lang == "rust" else "-O2"]
            compile_timeout = max(timeout, 30)
            try:
                b = subprocess.run([compiler, *flags, "-o", str(exe), str(path)], capture_output=True,
                                   encoding="utf-8", errors="replace", timeout=compile_timeout)
            except subprocess.TimeoutExpired:
                rep.err(path, f"compiler timeout after {compile_timeout}s")
                return None
            except FileNotFoundError as exc:
                rep.warn(path, f"compiler not found ({exc}); skipped run")
                return None
            if b.returncode != 0:
                rep.err(path, f"{Path(compiler).name} failed: {b.stderr[-1200:]}")
                return None
            cmd = [str(exe), str(n)]
        else:
            return None
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                               encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            rep.err(path, f"timeout after {timeout}s with N={n}")
            return None
        except FileNotFoundError as exc:
            rep.warn(path, f"runtime not found ({exc}); skipped run")
            return None
        if p.returncode != 0:
            rep.err(path, f"exit {p.returncode}: {(p.stderr or p.stdout)[-500:]}")
            return None
        lines = [l.strip() for l in p.stdout.strip().splitlines() if l.strip()]
        if len(lines) != 2:
            rep.err(path, f"stdout must be exactly 2 lines (checksum=, kernel_ns=), got {len(lines)}: {lines[:4]}")
            return None
        mc, mk = CHECKSUM_RE.match(lines[0]), KERNEL_RE.match(lines[1])
        if not mc or not mk:
            rep.err(path, f"bad output format: {lines}")
            return None
        return mc.group(1).lower(), int(mk.group(1))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------------------- cases
def validate_case(case_dir: Path, lang: str, rep: Report, do_run: bool) -> None:
    m = DIR_RE.match(case_dir.name)
    if not m:
        rep.err(case_dir, "directory must be named GSxxx-slug (lowercase, hyphens)")
        return
    meta = load_toml(case_dir / "case.toml", rep)
    if meta is None:
        return
    for key in ("rule", "language", "title", "description", "runnable"):
        if key not in meta:
            rep.err(case_dir / "case.toml", f"missing key '{key}'")
    if meta.get("rule") != m.group(1):
        rep.err(case_dir / "case.toml", f"rule {meta.get('rule')} != directory prefix {m.group(1)}")
    if meta.get("language") != lang:
        rep.err(case_dir / "case.toml", f"language {meta.get('language')} != parent dir {lang}")
    if "id" in meta:
        rep.warn(case_dir / "case.toml", "'id' is derived from the path; remove it")
    bad, good = code_file(case_dir, lang, "bad"), code_file(case_dir, lang, "good")
    for f in (bad, good):
        if not f.exists():
            rep.err(f, "missing")
    if not bad.exists() or not good.exists():
        return
    check_hints(bad, rep)
    check_hints(good, rep)
    expected = meta.get("expected") or []
    if not expected:
        rep.err(case_dir / "case.toml", "at least one [[expected]] finding is required")
    bad_lines = read_lines(bad)
    for e in expected:
        if not RULE_RE.match(str(e.get("rule", ""))):
            rep.err(case_dir / "case.toml", f"expected.rule invalid: {e}")
        if e.get("file") != bad.name:
            rep.err(case_dir / "case.toml", f"expected.file must be '{bad.name}': {e}")
        ln = e.get("line")
        if not isinstance(ln, int) or ln < 1 or ln > len(bad_lines):
            rep.err(case_dir / "case.toml", f"expected.line out of range: {e}")
        elif not bad_lines[ln - 1].strip():
            rep.err(case_dir / "case.toml", f"expected.line {ln} is blank")
    runnable = bool(meta.get("runnable"))
    if runnable and lang not in RUNNABLE:
        rep.err(case_dir / "case.toml", f"runnable=true but {lang} has no runtime here")
    if runnable:
        for key in ("bench_n", "default_n", "timeout_s", "build"):
            if key not in meta:
                rep.err(case_dir / "case.toml", f"runnable case missing '{key}'")
        if do_run and lang in RUNNABLE:
            n = min(meta.get("bench_n") or [meta.get("default_n", 1000)])
            t = float(meta.get("timeout_s", 10)) * 3
            rb = run_program(bad, lang, n, t, rep)
            rg = run_program(good, lang, n, t, rep)
            if rb and rg:
                if rb[0] != rg[0]:
                    rep.err(case_dir, f"checksum mismatch at N={n}: bad={rb[0]} good={rg[0]}")
                elif rb[1] < rg[1] * 0.8 and not meta.get("myth"):
                    rep.warn(case_dir, f"bad ({rb[1]} ns) not slower than good ({rg[1]} ns) at N={n}")
    rep.ok += 1


def validate_trap(trap_dir: Path, lang: str, rep: Report) -> None:
    meta = load_toml(trap_dir / "case.toml", rep)
    if meta is None:
        return
    if meta.get("expected"):
        rep.err(trap_dir / "case.toml", "traps must not have [[expected]]")
    for key in ("trap_for", "why_ok", "language"):
        if key not in meta:
            rep.err(trap_dir / "case.toml", f"missing key '{key}'")
    for r in meta.get("trap_for", []):
        if not RULE_RE.match(str(r)):
            rep.err(trap_dir / "case.toml", f"trap_for invalid rule {r}")
    code = code_file(trap_dir, lang, "code")
    if not code.exists():
        rep.err(code, "missing")
        return
    check_hints(code, rep)
    rep.ok += 1


def validate_app(app_dir: Path, rep: Report) -> None:
    gt = load_toml(app_dir / "GROUND_TRUTH.toml", rep)
    for f in ("README.md", "run_scenario.py"):
        if not (app_dir / f).exists():
            rep.err(app_dir / f, "missing")
    src = app_dir / "src"
    if not src.is_dir():
        rep.err(src, "missing src/ directory")
        return
    for f in src.rglob("*"):
        if f.is_file() and f.suffix in {".py", ".js", ".ts", ".cs", ".java", ".php", ".sql", ".html",
                                        ".css", ".go", ".jsx", ".tsx", ".mjs", ".cshtml", ".json"}:
            if "node_modules" in f.parts or "bin" in f.parts or "obj" in f.parts:
                continue
            check_hints(f, rep)
    if gt is None:
        return
    smells = gt.get("smell") or []
    if len(smells) < 8:
        rep.warn(app_dir, f"only {len(smells)} seeded smells (target ~12)")
    llm = sum(1 for s in smells if s.get("detection") == "llm")
    if smells and llm / len(smells) < 0.3:
        rep.warn(app_dir, f"only {llm}/{len(smells)} smells are detection='llm' (target ≥40%)")
    ids = set()
    for s in smells:
        for key in ("id", "rule", "file", "line", "detection", "metric", "note"):
            if key not in s:
                rep.err(app_dir / "GROUND_TRUTH.toml", f"smell missing '{key}': {s}")
        if s.get("id") in ids:
            rep.err(app_dir / "GROUND_TRUTH.toml", f"duplicate id {s.get('id')}")
        ids.add(s.get("id"))
        if s.get("detection") not in ("static", "llm"):
            rep.err(app_dir / "GROUND_TRUTH.toml", f"detection must be static|llm: {s.get('id')}")
        f = app_dir / str(s.get("file", ""))
        if not f.exists():
            rep.err(app_dir / "GROUND_TRUTH.toml", f"{s.get('id')}: file {s.get('file')} not found")
            continue
        lines = read_lines(f)
        ln = s.get("line")
        if not isinstance(ln, int) or not (1 <= ln <= len(lines)) or not lines[ln - 1].strip():
            rep.err(app_dir / "GROUND_TRUTH.toml", f"{s.get('id')}: line {ln} invalid/blank in {s.get('file')}")
    rep.ok += 1


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*", default=[str(DATASET)])
    ap.add_argument("--no-run", action="store_true", help="skip executing programs")
    args = ap.parse_args()
    rep = Report()
    targets = [Path(p).resolve() for p in args.paths]
    for kind in ("cases", "traps"):
        base = DATASET / kind
        if not base.is_dir():
            continue
        for lang_dir in sorted(p for p in base.iterdir() if p.is_dir()):
            if lang_dir.name not in EXT:
                rep.err(lang_dir, f"unknown language dir (allowed: {sorted(EXT)})")
                continue
            for d in sorted(p for p in lang_dir.iterdir() if p.is_dir()):
                if not any(d == t or t in d.parents or d in t.parents for t in targets):
                    continue
                if kind == "cases":
                    validate_case(d, lang_dir.name, rep, not args.no_run)
                else:
                    validate_trap(d, lang_dir.name, rep)
    apps = DATASET / "apps"
    if apps.is_dir():
        for d in sorted(p for p in apps.iterdir() if p.is_dir()):
            if any(d == t or t in d.parents or d in t.parents for t in targets):
                validate_app(d, rep)
    for w in rep.warnings:
        print(w)
    for e in rep.errors:
        print(e)
    print(f"\n{rep.ok} item(s) checked, {len(rep.errors)} error(s), {len(rep.warnings)} warning(s)")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
