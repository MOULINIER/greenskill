"""Command line interface (frozen contract - docs/contracts.md §6).

::

    greenscan.py [PATHS…] [--format text|brief|json|sarif|md] [-o FILE] [--json-out FILE] [--top N]
                 [--rules GS101,GS5*] [--exclude GLOB] [--min-confidence low|medium|high]
                 [--changed [REF]] [--baseline old.json] [--fail-on SEVERITY]
                 [--explain GS101] [--explain-score] [--list-rules] [--hook] [--no-color]

Exit codes: 0 = OK, 1 = ``--fail-on`` threshold reached, 2 = usage / IO error.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import replace
from pathlib import Path

from . import VERSION
from .model import CONF_RANK, SEVERITIES, SEV_RANK


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass


def build_parser() -> argparse.ArgumentParser:
    """Argument parser (kept in one place so docs and tests can introspect it)."""
    p = argparse.ArgumentParser(
        prog="greenscan",
        description="GreenSkill static scanner: detects code that over-consumes CPU, memory, I/O, network, DB, "
                    "front-end resources (stdlib only).",
    )
    p.add_argument("paths", nargs="*", help="files or directories to scan (default: .)")
    p.add_argument("--format", choices=("text", "brief", "json", "sarif", "md"), default=None,
                   help="output format (default text; brief = one line per finding, LLM friendly)")
    p.add_argument("-o", "--output", metavar="FILE", help="write the report to FILE instead of stdout")
    p.add_argument("--json-out", metavar="FILE",
                   help="also write the full JSON report (e.g. a baseline) to FILE, whatever --format/-o say")
    p.add_argument("--top", type=int, metavar="N", help="only keep the N most impactful findings")
    p.add_argument("--rules", metavar="PATTERNS", help="comma separated rule ids or globs (GS101,GS5*)")
    p.add_argument("--exclude", metavar="GLOB", action="append", default=[],
                   help="exclude paths matching GLOB (repeatable, comma separated)")
    p.add_argument("--min-confidence", choices=("low", "medium", "high"),
                   help="minimum confidence (default: medium for brief, low for other formats and --json-out)")
    p.add_argument("--changed", nargs="?", const="HEAD", metavar="REF",
                   help="only scan files changed vs git REF (default HEAD) + untracked files")
    p.add_argument("--baseline", metavar="JSON", help="previous JSON report: only report new findings")
    p.add_argument("--fail-on", choices=SEVERITIES, metavar="SEVERITY",
                   help="exit 1 if a finding has severity >= SEVERITY (info|minor|major|critical|blocker)")
    p.add_argument("--explain", metavar="RULE", help="print the knowledge-base entry of RULE and exit")
    p.add_argument("--explain-score", action="store_true", help="explain how the score/grade is computed")
    p.add_argument("--list-rules", action="store_true", help="print the rule x language matrix and exit")
    p.add_argument("--hook", action="store_true", help="Claude Code PostToolUse hook mode (reads JSON on stdin)")
    p.add_argument("--no-color", action="store_true", help="disable ANSI colors in text output")
    p.add_argument("--version", action="version", version=f"greenscan {VERSION}")
    return p


def _split_csv(values: list[str] | str | None) -> list[str]:
    if not values:
        return []
    if isinstance(values, str):
        values = [values]
    out: list[str] = []
    for v in values:
        out.extend(x.strip() for x in v.split(",") if x.strip())
    return out


def _emit(text: str, output: str | None) -> None:
    if output:
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        Path(output).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
        if text and not text.endswith("\n"):
            sys.stdout.write("\n")


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns the process exit code."""
    _configure_stdio()
    args = build_parser().parse_args(argv)

    if args.hook:
        from .hook import run_hook
        return run_hook(sys.stdin)

    if args.list_rules:
        from .registry import rule_matrix
        matrix = rule_matrix()
        if args.format == "json":
            _emit(json.dumps(matrix, indent=2, ensure_ascii=False), args.output)
        else:
            from . import meta
            lines = [f"{rid}  {meta.get(rid)['title'][:60]:<60}  {', '.join(langs)}" for rid, langs in matrix.items()]
            lines.append(f"\n{len(matrix)} rules, {sum(len(v) for v in matrix.values())} rule x language pairs")
            _emit("\n".join(lines), args.output)
        return 0

    if args.explain:
        from .output import explain_rule
        text = explain_rule(args.explain.strip().upper())
        _emit(text, args.output)
        return 0 if not text.startswith("Règle inconnue") else 2

    if args.explain_score:
        from .score import explain
        _emit(explain(), args.output)
        return 0

    from .engine import ScanOptions, scan, changed_files

    paths = list(args.paths) or ["."]
    changed_ref = args.changed
    # ``--changed src/`` : argparse took the path as REF → treat it as a path when it exists on disk.
    if changed_ref and changed_ref != "HEAD" and os.path.exists(changed_ref):
        if not args.paths:
            paths = [changed_ref]
        else:
            paths.insert(0, changed_ref)
        changed_ref = "HEAD"

    only_files: set[str] | None = None
    if changed_ref:
        only_files = changed_files(paths, changed_ref)
        if only_files is None:
            sys.stderr.write("greenscan: --changed requires a git repository\n")
            return 2

    for p in paths:
        if not os.path.exists(p):
            sys.stderr.write(f"greenscan: path not found: {p}\n")
            return 2

    opts = ScanOptions(
        rules=_split_csv(args.rules),
        exclude=_split_csv(args.exclude),
        min_confidence=args.min_confidence or "low",
        only_files=only_files,
    )
    result = scan(paths, opts)

    if args.baseline:
        from .engine import apply_baseline
        try:
            apply_baseline(result, args.baseline)
        except (OSError, ValueError) as exc:
            sys.stderr.write(f"greenscan: cannot read baseline {args.baseline}: {exc}\n")
            return 2

    if args.json_out:
        from . import output as _out
        try:
            _emit(_out.render(result, "json", color=False), args.json_out)
        except OSError as exc:
            sys.stderr.write(f"greenscan: cannot write {args.json_out}: {exc}\n")
            return 2

    fmt = args.format or "text"
    top = args.top if args.top and args.top > 0 else None
    findings = sorted(result.findings, key=lambda f: -f.impact_score()) if top else result.findings
    displayed = findings
    if fmt == "brief" and args.min_confidence is None:
        displayed = [f for f in findings if f.confidence != "low"]

    from . import output
    color = (fmt == "text" and not args.no_color and not args.output and sys.stdout.isatty()
             and os.environ.get("NO_COLOR") is None)
    _emit(output.render(replace(result, findings=displayed[:top]), fmt, color=color), args.output)

    if args.fail_on:
        threshold = SEV_RANK[args.fail_on]
        if any(SEV_RANK.get(f.severity, 2) >= threshold for f in findings[:top]):
            return 1
    return 0


__all__ = ["main", "build_parser", "CONF_RANK"]
