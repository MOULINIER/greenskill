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
from .lang import (DEFAULT_SKIP_DIRS, MAX_TEXT_BYTES, MINIFIED_NAME, SourceFile, blank, blank_php_html,
                   detect_language, discover, extract_blocks, load_text, php_html_part)
from .lexer import BRACE_LANGS, CodeIndex, build_brace_index, mask
from .model import CONF_RANK, Finding, conf_rank
from .registry import Detector, FileContext, detectors_for, project_detectors, run_call_rules

_SUPPRESS = re.compile(r"greenskill\s*:\s*ignore\b\s*([A-Z0-9*,\s]*)", re.I)
_SUPPRESS_SPLIT = re.compile(r"[,\s]+")
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
_RULES_LOADED = False

#: Known source-code extensions used to detect languages outside ``lang.detect_language`` coverage.
#: Kept in one place; any extension later added to ``lang.py`` automatically shifts from unsupported to supported.
KNOWN_CODE_EXTS: frozenset[str] = frozenset({
    # C / C++ / Objective-C
    ".c", ".h", ".cc", ".cpp", ".cxx", ".c++", ".hh", ".hpp", ".hxx", ".h++", ".inl", ".ipp", ".tpp", ".ino",
    ".m", ".mm",
    # Systems / native / hardware
    ".rs", ".zig", ".d", ".nim", ".cr", ".v", ".sv", ".vhd", ".vhdl", ".asm", ".s",
    # JVM / mobile
    ".kt", ".kts", ".scala", ".sc", ".swift", ".dart", ".groovy",
    # Scripting / data / shell
    ".rb", ".rake", ".lua", ".pl", ".pm", ".r", ".jl", ".sh", ".bash", ".zsh", ".ps1",
    # Functional / BEAM / ML
    ".hs", ".ml", ".mli", ".ex", ".exs", ".erl", ".hrl", ".clj", ".cljs", ".cljc", ".fs", ".fsx", ".elm",
    # Shaders / GPU
    ".glsl", ".hlsl", ".vert", ".frag", ".comp", ".geom", ".tesc", ".tese", ".wgsl", ".cu", ".cuh", ".cl", ".metal",
    # Other compiled / smart contracts / legacy
    ".vb", ".f90", ".f95", ".f03", ".sol", ".pas", ".ada", ".adb", ".ads",
})


def _ensure_rules() -> None:
    global _RULES_LOADED
    if not _RULES_LOADED:
        from . import rules as _  # noqa: F401  (registers detectors)
        _RULES_LOADED = True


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
    coverage: dict[str, Any] = field(default_factory=dict)
    score: dict[str, Any] = field(default_factory=dict)
    baseline: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "tool": TOOL, "version": VERSION, "root": self.root,
            "stats": {"files": self.files, "loc": self.loc, "duration_ms": self.duration_ms,
                      "languages": self.languages},
            "coverage": self.coverage,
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


def _match_exclude(rel: str, patterns: list[str]) -> bool:
    if not patterns:
        return False
    parts = rel.split("/")
    for pat in patterns:
        pat = pat.replace("\\", "/").rstrip("/")
        if fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch(rel, pat + "/*") or fnmatch.fnmatch(rel, "*/" + pat):
            return True
        if any(fnmatch.fnmatch(part, pat) for part in parts):
            return True
    return False


def _count_file_loc_bytes(fp: Path, size: int) -> int | None:
    """Fast non-blank line count for an unsupported source file (returns ``None`` for binary/oversized)."""
    if size > MAX_TEXT_BYTES:
        return None
    if size == 0:
        return 0
    try:
        raw = fp.read_bytes()
    except OSError:
        return None
    if b"\x00" in raw[:8192]:
        return None
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    return sum(1 for ln in raw.splitlines() if ln.strip())


def _count_unsupported_code(paths: list[str], root: Path, exclude: list[str],
                            only_files: set[str] | None) -> tuple[int, dict[str, dict[str, int]]]:
    """Count source LOC and files in ``paths`` whose extension is code not handled by ``detect_language``."""
    abs_paths = [Path(p).resolve() for p in paths]
    seen: set[str] = set()
    ext_files: Counter[str] = Counter()
    ext_loc: Counter[str] = Counter()

    def check(fp: Path, name: str) -> None:
        ext = os.path.splitext(name)[1].lower()
        if ext not in KNOWN_CODE_EXTS:
            return
        key = os.path.normcase(str(fp))
        if key in seen:
            return
        seen.add(key)
        if only_files is not None and key not in only_files:
            return
        lang, _ = detect_language(fp)
        if lang is not None:
            return
        if MINIFIED_NAME.search(name):
            return
        if exclude:
            try:
                rel = fp.relative_to(root).as_posix()
            except ValueError:
                rel = fp.as_posix()
            if _match_exclude(rel, exclude):
                return
        try:
            size = fp.stat().st_size
        except OSError:
            return
        floc = _count_file_loc_bytes(fp, size)
        if floc is None:
            return
        ext_files[ext] += 1
        ext_loc[ext] += floc

    for p in abs_paths:
        if p.is_file():
            check(p, p.name)
            continue
        for dirpath, dirnames, filenames in os.walk(p):
            dirnames[:] = [d for d in dirnames
                           if d not in DEFAULT_SKIP_DIRS and (not d.startswith(".") or d == ".github")]
            if exclude:
                base = Path(dirpath)
                kept = []
                for d in dirnames:
                    try:
                        drel = (base / d).relative_to(root).as_posix()
                    except ValueError:
                        drel = d
                    if not _match_exclude(drel, exclude):
                        kept.append(d)
                dirnames[:] = kept
            for fn in filenames:
                ext = os.path.splitext(fn)[1].lower()
                if ext in KNOWN_CODE_EXTS:
                    check(Path(dirpath) / fn, fn)

    sorted_exts = sorted(ext_files, key=lambda e: (-ext_loc[e], -ext_files[e], e))
    by_ext = {e: {"files": ext_files[e], "loc": ext_loc[e]} for e in sorted_exts}
    return sum(ext_loc.values()), by_ext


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
                masked = _HTML_COMMENT.sub(lambda m: blank(m.group(0)), text)
                index = CodeIndex(text, masked, [], [])
            else:
                masked, lits = mask(text, m_lang)
                index = CodeIndex(text, masked, lits, [])
    ctx = FileContext(rel=sf.rel, lang=lang, segment=segment, text=text, masked=index.masked, index=index,
                      kind=sf.kind, size=sf.size, tree=getattr(index, "tree", None), project=project)
    return ctx


def _run(ctx: FileContext, wanted: Callable[[str], bool] | None,
         det_cache: dict[tuple[str, str], list[Detector]] | None = None) -> list[Finding]:
    if det_cache is not None:
        key = (ctx.lang, ctx.segment)
        dets = det_cache.get(key)
        if dets is None:
            dets = detectors_for(ctx.lang, ctx.segment, wanted)
            det_cache[key] = dets
    else:
        dets = detectors_for(ctx.lang, ctx.segment, wanted)
    for det in dets:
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


def scan_file(sf: SourceFile, project: ProjectData, wanted: Callable[[str], bool] | None,
              det_cache: dict[tuple[str, str], list[Detector]] | None = None) -> list[Finding]:
    """Run all applicable detectors on one file (all its views)."""
    _ensure_rules()
    findings: list[Finding] = []
    if sf.kind == "asset":
        ctx = FileContext(rel=sf.rel, lang="asset", segment="asset", text="", masked="",
                          index=CodeIndex("", "", [], []), kind="asset", size=sf.size, project=project)
        ctx.cache["path"] = sf.path
        return _run(ctx, wanted, det_cache)
    text = sf.text
    lang = sf.language
    if sf.kind == "config":
        return _run(_make_ctx(sf, "config", "config", text, project), wanted, det_cache)
    if sf.kind in ("component",) or lang == "html":
        findings += _run(_make_ctx(sf, "html", "html", text, project), wanted, det_cache)
        for blang, btext in extract_blocks(text, sf.path.name):
            findings += _run(_make_ctx(sf, blang, "code", btext, project), wanted, det_cache)
        return findings
    if sf.kind == "template":
        findings += _run(_make_ctx(sf, "html", "html", text, project), wanted, det_cache)
        tctx = _make_ctx(sf, lang, "template", text, project,
                         index=CodeIndex(text, text, [], []))
        findings += _run(tctx, wanted, det_cache)
        for blang, btext in extract_blocks(text, sf.path.name):
            if blang != "css":
                findings += _run(_make_ctx(sf, blang, "code", btext, project), wanted, det_cache)
        return findings
    if lang == "php" and "?>" in text:
        html = php_html_part(text)
        if html.strip():
            findings += _run(_make_ctx(sf, "html", "html", html, project), wanted, det_cache)
        ctx = _make_ctx(sf, "php", "code", blank_php_html(text), project)
        ctx.text = text  # snippets from the real source
        findings += _run(ctx, wanted, det_cache)
        return findings
    ctx = _make_ctx(sf, lang, "code", text, project)
    project.contexts[sf.rel] = ctx
    return _run(ctx, wanted, det_cache)


def _suppressed(f: Finding, lines: list[str]) -> bool:
    for ln in (f.line, f.line - 1):
        if 1 <= ln <= len(lines):
            m = _SUPPRESS.search(lines[ln - 1])
            if m:
                ids = [x.strip().upper() for x in _SUPPRESS_SPLIT.split(m.group(1)) if x.strip()]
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
    _ensure_rules()
    opts = opts or ScanOptions()
    t0 = time.perf_counter()
    root, files = discover(paths, opts.exclude, opts.only_files)
    wanted = rule_filter(opts.rules)
    det_cache: dict[tuple[str, str], list[Detector]] = {}
    project = ProjectData()
    findings: list[Finding] = []
    lines_by_file: dict[str, list[str]] = {}
    langs: Counter[str] = Counter()
    loc = 0
    supported_code_loc = 0
    scanned = 0
    for sf in files:
        if sf.kind != "asset":
            if not load_text(sf):
                continue
            lines_by_file[sf.rel] = sf.lines
            floc = _count_loc(sf.lines)
            loc += floc
            if sf.kind != "config":
                supported_code_loc += floc
        scanned += 1
        langs[sf.language] += 1
        project.files.append(sf.rel)
        findings += scan_file(sf, project, wanted, det_cache)
    for pdet in project_detectors(wanted):
        try:
            findings += pdet(project) or []
        except Exception:
            if os.environ.get("GREENSCAN_DEBUG"):
                raise
    unsupported_code_loc, unsupported_by_ext = _count_unsupported_code(paths, root, opts.exclude, opts.only_files)
    total_code_loc = supported_code_loc + unsupported_code_loc
    raw_ratio = (supported_code_loc / total_code_loc) if total_code_loc > 0 else 1.0
    coverage: dict[str, Any] = {
        "supported_loc": supported_code_loc,
        "unsupported_loc": unsupported_code_loc,
        "ratio": round(raw_ratio, 4),
        "unsupported_by_ext": unsupported_by_ext,
    }
    findings = _finalize(findings, lines_by_file)
    if wanted is not None:
        findings = [f for f in findings if wanted(f.rule)]
    minc = CONF_RANK.get(opts.min_confidence, 0)
    findings = [f for f in findings if conf_rank(f.confidence) >= minc]
    disp_root = paths[0] if len(paths) == 1 else str(root)
    res = ScanResult(root=disp_root.replace("\\", "/"), findings=findings, files=scanned, loc=loc,
                     languages=dict(sorted(langs.items())), coverage=coverage)
    res.score = compute(findings, loc, coverage_ratio=raw_ratio)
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
