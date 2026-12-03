#!/usr/bin/env python3
"""Measure greenscan recall/precision on dataset/cases, dataset/traps and dataset/apps (static smells).

Usage: py tests/scanner/eval_dataset.py [-v] [--filter SUBSTR] [--json OUT]

Metrics (only on rule×language pairs implemented, from ``--list-rules``):
* recall    = expected findings matched (same rule, |line - expected| <= 2) / expected
* precision = TP / (TP + FP) where FP = findings of the case rule in bad.* not matching an expectation
              + findings of the case rule in good.* + findings of trap_for rules in traps.
Findings of *other* rules in bad files are reported as "extra" (unlabelled, not counted).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import tomllib
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".claude" / "skills" / "greenskill-analyser" / "scripts"))

from greenscan.engine import ScanOptions, scan  # noqa: E402
from greenscan.registry import rule_matrix  # noqa: E402

TOL = 2


def scan_file(path: Path) -> list:
    return scan([str(path)], ScanOptions()).findings


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-v", "--verbose", action="store_true")
    ap.add_argument("--filter", default="")
    ap.add_argument("--json")
    args = ap.parse_args()
    matrix = rule_matrix()
    stats = defaultdict(lambda: {"tp": 0, "fn": 0, "fp": 0})
    problems: list[str] = []
    noise_good = 0
    t0 = time.perf_counter()
    nfiles = 0
    for ct in sorted((ROOT / "dataset" / "cases").glob("*/*/case.toml")):
        d = ct.parent
        rel = d.relative_to(ROOT / "dataset").as_posix()
        if args.filter and args.filter not in rel:
            continue
        case = tomllib.loads(ct.read_text(encoding="utf-8"))
        rule, lang = case.get("rule"), case.get("language")
        implemented = lang in matrix.get(rule, [])
        bad_files = sorted({e["file"] for e in case.get("expected", [])}) or [p.name for p in d.glob("bad.*")]
        key = f"{rule}/{lang}"
        for bf in bad_files:
            fs = scan_file(d / bf)
            nfiles += 1
            exp = [e for e in case.get("expected", []) if e["file"] == bf]
            used = set()
            for e in exp:
                hit = next((i for i, f in enumerate(fs) if f.rule == e["rule"] and abs(f.line - e["line"]) <= TOL
                            and i not in used), None)
                if not (lang in matrix.get(e["rule"], [])):
                    continue
                if hit is None:
                    stats[f"{e['rule']}/{lang}"]["fn"] += 1
                    problems.append(f"FN {rel}/{bf}:{e['line']} {e['rule']}  got: "
                                    + ", ".join(f"{f.rule}@{f.line}" for f in fs))
                else:
                    used.add(hit)
                    stats[f"{e['rule']}/{lang}"]["tp"] += 1
            exp_rules = {e["rule"] for e in exp}
            for i, f in enumerate(fs):
                if i in used:
                    continue
                if f.rule in exp_rules:
                    stats[f"{f.rule}/{lang}"]["fp"] += 1
                    problems.append(f"FP-bad {rel}/{bf}:{f.line} {f.rule} ({f.confidence}) {f.snippet[:80]!r}")
                elif args.verbose:
                    problems.append(f"extra {rel}/{bf}:{f.line} {f.rule} ({f.confidence}) {f.snippet[:60]!r}")
        for gf in d.glob("good.*"):
            fs = scan_file(gf)
            nfiles += 1
            for f in fs:
                if f.rule == rule:
                    if implemented:
                        stats[key]["fp"] += 1
                    problems.append(f"FP-good {rel}/{gf.name}:{f.line} {f.rule} ({f.confidence}) {f.snippet[:80]!r}")
                else:
                    noise_good += 1
                    if args.verbose:
                        problems.append(f"noise-good {rel}/{gf.name}:{f.line} {f.rule} ({f.confidence})")
    trap_total = trap_clean = 0
    for ct in sorted((ROOT / "dataset" / "traps").glob("*/*/case.toml")):
        d = ct.parent
        rel = d.relative_to(ROOT / "dataset").as_posix()
        if args.filter and args.filter not in rel:
            continue
        case = tomllib.loads(ct.read_text(encoding="utf-8"))
        trap_for = case.get("trap_for", [])
        lang = case.get("language") or d.parent.name
        dirty = False
        for code in [p for p in d.iterdir() if p.name != "case.toml" and p.is_file()]:
            fs = scan_file(code)
            nfiles += 1
            for f in fs:
                if f.rule in trap_for:
                    dirty = True
                    stats[f"{f.rule}/{lang}"]["fp"] += 1
                    problems.append(f"FP-trap {rel}/{code.name}:{f.line} {f.rule} ({f.confidence}) {f.snippet[:80]!r}")
        trap_total += 1
        trap_clean += not dirty
    elapsed = time.perf_counter() - t0
    tp = sum(s["tp"] for s in stats.values())
    fn = sum(s["fn"] for s in stats.values())
    fp = sum(s["fp"] for s in stats.values())
    for p in problems:
        print(p)
    print()
    print(f"{'rule/lang':<22} tp  fn  fp")
    for k in sorted(stats):
        s = stats[k]
        if s["fn"] or s["fp"] or args.verbose:
            print(f"{k:<22} {s['tp']:>2} {s['fn']:>3} {s['fp']:>3}")
    rec = tp / (tp + fn) if tp + fn else 1.0
    prec = tp / (tp + fp) if tp + fp else 1.0
    print(f"\nTOTAL tp={tp} fn={fn} fp={fp}  recall={rec:.1%}  precision={prec:.1%}  traps clean "
          f"{trap_clean}/{trap_total}  noise(other rules in good files)={noise_good}  files={nfiles} "
          f"time={elapsed:.1f}s")
    if args.json:
        Path(args.json).write_text(json.dumps({"recall": rec, "precision": prec, "tp": tp, "fn": fn, "fp": fp,
                                               "traps_clean": trap_clean, "traps": trap_total,
                                               "per_rule": stats}, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
