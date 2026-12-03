"""Scan orchestration: discovery → per-file views → detectors → suppression/filters → metadata/score."""
from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from . import TOOL, VERSION, meta
from .lang import SourceFile, blank, discover, extract_blocks, blank_php_html, load_text, php_html_part
from .lexer import BRACE_LANGS, CodeIndex, build_brace_index, mask
from .model import CONF_RANK, Finding, conf_rank
from .registry import FileContext, detectors_for, project_detectors, run_call_rules

_SUPPRESS = re.compile(r"greenskill\s*:\s*ignore\b\s*([A-Z0-9*,\s]*)", re.I)


@dataclass
class ScanOptions:
    rules: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)
    min_confidence: str = "low"
    only_files: set[str] | None = None


@dataclass
class ProjectData:
    """Cross-file data collected during the scan (for project detectors such as GS509/GS407)."""

    sql_statements: list = field(default_factory=list)  # (rel, lang, Stmt, CodeIndex)
    files: list[str] = field(default_factory=list)
    texts: dict[str, str] = field(default_factory=dict)       # rel → text for js/ts/cs/py (small projects)
    contexts: dict[str, FileContext] = field(default_factory=dict)


@dataclass
class ScanResult:
    root: str
    findings: list[Finding]
    files: int = 0
    loc: int = 0
    duration_ms: int = 0
    languages: dict[str, int] = field(default_factory=dict)
    score: dict[str, Any] = field(default_factory=dict)
    baseline: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "tool": TOOL, "version": VERSION, "root": self.root,
            "stats": {"files": self.files, "loc": self.loc, "duration_ms": self.duration_ms,
                      "languages": self.languages},
            "score": self.score,
            "findings": [f.to_dict() for f in self.findings],
        }
        if self.baseline is not None:
            d["baseline"] = self.baseline
        return d


def rule_filter(patterns: list[str]) -> Callable[[str], bool] | None:
    """Predicate for ``--rules`` (ids or globs, case-insensitive)."""
    if not patterns:
        return None
    pats = [p.upper() for p in patterns]
    return lambda rid: any(fnmatch.fnmatchcase(rid.upper(), p) for p in pats)


def _count_loc(lines: list[str]) -> int:
    return sum(1 for ln in lines if ln.strip())


def _make_ctx(sf: SourceFile, lang: str, segment: str, text: str, project: ProjectData,
              index: CodeIndex | None = None) -> FileContext:
    if index is None:
        if lang == "python":
            from .pyctx import build_py_index
            index = build_py_index(text)
        elif lang in BRACE_LANGS:
            index = build_brace_index(text, lang)
        else:
            m_lang = lang if lang in ("sql", "css", "dockerfile") else "html"
            if m_lang == "html":
                masked = re.sub(r"<!--.*?-->", lambda m: blank(m.group(0)), text, flags=re.S)
                index = CodeIndex(text, masked, [], [])
            else:
                masked, lits = mask(text, m_lang)
                index = CodeIndex(text, masked, lits, [])
    ctx = FileContext(rel=sf.rel, lang=lang, segment=segment, text=text, masked=index.masked, index=index,
                      kind=sf.kind, size=sf.size, tree=getattr(index, "tree", None), project=project)
    return ctx


def _run(ctx: FileContext, wanted: Callable[[str], bool] | None) -> list[Finding]:
    for det in detectors_for(ctx.lang, ctx.segment, wanted):
        try:
            det(ctx)
        except RecursionError:
            continue
        except Exception as exc:  # a broken detector must never kill the scan
            if os.environ.get("GREENSCAN_DEBUG"):
                raise
            ctx.cache.setdefault("errors", []).append(f"{det.__name__}: {exc!r}")
    if ctx.segment == "code":
        try:
            run_call_rules(ctx, wanted)
        except Exception:
            if os.environ.get("GREENSCAN_DEBUG"):
                raise
    return ctx.findings


def scan_file(sf: SourceFile, project: ProjectData, wanted: Callable[[str], bool] | None) -> list[Finding]:
    """Run all applicable detectors on one file (all its views)."""
    from . import rules as _  # noqa: F401  (registers detectors)
    findings: list[Finding] = []
    if sf.kind == "asset":
        ctx = FileContext(rel=sf.rel, lang="asset", segment="asset", text="", masked="",
                          index=CodeIndex("", "", [], []), kind="asset", size=sf.size, project=project)
        ctx.cache["path"] = sf.path
        return _run(ctx, wanted)
    text = sf.text
    lang = sf.language
    if sf.kind == "config":
        return _run(_make_ctx(sf, "config", "config", text, project), wanted)
    if sf.kind in ("component",) or lang == "html":
        findings += _run(_make_ctx(sf, "html", "html", text, project), wanted)
        for blang, btext in extract_blocks(text, sf.path.name):
            findings += _run(_make_ctx(sf, blang, "code", btext, project), wanted)
        return findings
    if sf.kind == "template":
        findings += _run(_make_ctx(sf, "html", "html", text, project), wanted)
        tctx = _make_ctx(sf, lang, "template", text, project,
                         index=CodeIndex(text, text, [], []))
        findings += _run(tctx, wanted)
        for blang, btext in extract_blocks(text, sf.path.name):
            if blang != "css":
                findings += _run(_make_ctx(sf, blang, "code", btext, project), wanted)
        return findings
    if lang == "php" and "?>" in text:
        html = php_html_part(text)
        if html.strip():
            findings += _run(_make_ctx(sf, "html", "html", html, project), wanted)
        ctx = _make_ctx(sf, "php", "code", blank_php_html(text), project)
        ctx.text = text  # snippets from the real source
        findings += _run(ctx, wanted)
        return findings
    ctx = _make_ctx(sf, lang, "code", text, project)
    project.contexts[sf.rel] = ctx
    return _run(ctx, wanted)


def _suppressed(f: Finding, lines: list[str]) -> bool:
    for ln in (f.line, f.line - 1):
        if 1 <= ln <= len(lines):
            m = _SUPPRESS.search(lines[ln - 1])
            if m:
                ids = [x.strip().upper() for x in re.split(r"[,\s]+", m.group(1)) if x.strip()]
                if not ids or any(fnmatch.fnmatchcase(f.rule, i) for i in ids):
                    return True
    return False


def _snippet(lines: list[str], line: int, end_line: int | None) -> str:
    if not lines:
        return ""
    end = min(end_line or line, line + 2, len(lines))
    chunk = [lines[i - 1].strip() for i in range(max(1, line), max(line, end) + 1) if 0 < i <= len(lines)]
    s = "\n".join(c for c in chunk if c)
    return s[:240]


def _finalize(findings: list[Finding], lines_by_file: dict[str, list[str]]) -> list[Finding]:
    """Fill metadata, snippets, fingerprints; drop suppressed and duplicate findings."""
    best: dict[tuple[str, str, int], Finding] = {}
    for f in findings:
        lines = lines_by_file.get(f.file, [])
        if _suppressed(f, lines):
            continue
        md = meta.get(f.rule)
        f.title = f.title or md["title"]
        f.category = f.category or md["category"]
        f.severity = f.severity or md["severity"]
        f.detection = f.detection or md["detection"] if md["detection"] != "llm" else (f.detection or "heuristic")
        f.impact = f.impact or md["impact"]
        f.refs = f.refs or md["refs"]
        f.fix = f.fix or md["fix"]
        if f.end_line is None or f.end_line < f.line:
            f.end_line = f.line
        if not f.snippet:
            f.snippet = _snippet(lines, f.line, f.line)
        f.compute_fingerprint()
        key = (f.rule, f.file, f.line)
        prev = best.get(key)
        if prev is None or conf_rank(f.confidence) > conf_rank(prev.confidence):
            best[key] = f
    out = list(best.values())
    out.sort(key=lambda f: (f.file, f.line, f.rule))
    return out


def scan(paths: list[str], opts: ScanOptions | None = None) -> ScanResult:
    """Scan ``paths`` and return a :class:`ScanResult` (findings sorted by file/line)."""
    from .score import compute
    opts = opts or ScanOptions()
    t0 = time.perf_counter()
    root, files = discover(paths, opts.exclude, opts.only_files)
    wanted = rule_filter(opts.rules)
    project = ProjectData()
    findings: list[Finding] = []
    lines_by_file: dict[str, list[str]] = {}
    langs: Counter[str] = Counter()
    loc = 0
    scanned = 0
    for sf in files:
        if sf.kind != "asset":
            if not load_text(sf):
                continue
            lines_by_file[sf.rel] = sf.lines
            loc += _count_loc(sf.lines)
        scanned += 1
        langs[sf.language] += 1
        project.files.append(sf.rel)
        findings += scan_file(sf, project, wanted)
    for pdet in project_detectors(wanted):
        try:
            findings += pdet(project) or []
        except Exception:
            if os.environ.get("GREENSCAN_DEBUG"):
                raise
    findings = _finalize(findings, lines_by_file)
    if wanted is not None:
        findings = [f for f in findings if wanted(f.rule)]
    minc = CONF_RANK.get(opts.min_confidence, 0)
    findings = [f for f in findings if conf_rank(f.confidence) >= minc]
    disp_root = paths[0] if len(paths) == 1 else str(root)
    res = ScanResult(root=disp_root.replace("\\", "/"), findings=findings, files=scanned, loc=loc,
                     languages=dict(sorted(langs.items())))
    res.score = compute(findings, loc)
    res.duration_ms = int((time.perf_counter() - t0) * 1000)
    return res


# ---------------------------------------------------------------------------------------------------------
# --changed / --baseline
# ---------------------------------------------------------------------------------------------------------
def changed_files(paths: list[str], ref: str) -> set[str] | None:
    """Absolute normalised paths of files changed vs ``ref`` + untracked files (``None`` if not a repo)."""
    base = Path(paths[0] if paths else ".").resolve()
    cwd = base if base.is_dir() else base.parent
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=cwd, capture_output=True, text=True,
                             timeout=20)
        if top.returncode != 0:
            return None
        toplevel = Path(top.stdout.strip())
        out: set[str] = set()
        for cmd in (["git", "diff", "--name-only", ref, "--"], ["git", "ls-files", "--others", "--exclude-standard"]):
            r = subprocess.run(cmd, cwd=toplevel, capture_output=True, text=True, timeout=30)
            if r.returncode != 0 and cmd[1] == "diff":
                r = subprocess.run(["git", "diff", "--name-only", "--"], cwd=toplevel, capture_output=True,
                                   text=True, timeout=30)
            for name in r.stdout.splitlines():
                if name.strip():
                    out.add(os.path.normcase(str((toplevel / name.strip()).resolve())))
        return out
    except (OSError, subprocess.SubprocessError):
        return None


def apply_baseline(result: ScanResult, baseline_path: str) -> None:
    """Keep only findings absent from the baseline (multiset match on fingerprint)."""
    data = json.loads(Path(baseline_path).read_text(encoding="utf-8"))
    old = data.get("findings", []) if isinstance(data, dict) else []
    old_fps = Counter(str(f.get("fingerprint", "")) for f in old if isinstance(f, dict))
    remaining = Counter(old_fps)
    new: list[Finding] = []
    unchanged = 0
    for f in result.findings:
        if remaining.get(f.fingerprint, 0) > 0:
            remaining[f.fingerprint] -= 1
            unchanged += 1
        else:
            new.append(f)
    fixed = sum(v for v in remaining.values() if v > 0)
    old_score = (data.get("score") or {}).get("value") if isinstance(data, dict) else None
    delta = round(result.score.get("value", 0) - old_score, 1) if isinstance(old_score, (int, float)) else None
    result.baseline = {"file": baseline_path.replace("\\", "/"), "new": len(new), "fixed": fixed,
                       "unchanged": unchanged, "score_delta": delta,
                       "previous_grade": (data.get("score") or {}).get("grade") if isinstance(data, dict) else None}
    result.findings = new
