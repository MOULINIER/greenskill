"""Claude Code ``PostToolUse`` hook mode (``--hook``).

Reads the hook JSON on stdin, scans only ``tool_input.file_path`` and reports - through
``hookSpecificOutput.additionalContext`` - the findings that are *new* for this session, with confidence
``high`` and severity ≥ ``major``. A per-session cache (temp dir, keyed by ``session_id``) stores the
fingerprints already shown. Always exits 0 and prints nothing when there is nothing new.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import IO

from .model import SEV_RANK

_MAX_REPORTED = 8


def _cache_path(session_id: str) -> Path:
    key = hashlib.sha1((session_id or "nosession").encode()).hexdigest()[:16]
    d = Path(tempfile.gettempdir()) / "greenscan-hook"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{key}.json"


def _preexisting(payload: dict, fp: Path) -> set[str]:
    """Fingerprints of the file *before* the edit (``tool_response.originalFile`` of Edit/Write), so that
    pre-existing findings are not reported as new on the first edit of a file in the session."""
    resp = payload.get("tool_response")
    original = resp.get("originalFile") if isinstance(resp, dict) else None
    if not isinstance(original, str) or not original:
        return set()
    from .engine import ScanOptions, scan
    with tempfile.TemporaryDirectory(prefix="greenscan-pre-") as d:
        tmp = Path(d) / fp.name  # same basename → same relative path → comparable fingerprints
        tmp.write_text(original, encoding="utf-8", newline="")
        res = scan([str(tmp)], ScanOptions(min_confidence="high"))
    return {f.fingerprint for f in res.findings}


def run_hook(stdin: IO[str]) -> int:
    try:
        payload = json.loads(stdin.read() or "{}")
    except ValueError:
        return 0
    try:
        tool_input = payload.get("tool_input") or {}
        file_path = tool_input.get("file_path") or tool_input.get("path") or tool_input.get("notebook_path")
        if not file_path:
            return 0
        cwd = payload.get("cwd") or os.getcwd()
        fp = Path(file_path)
        if not fp.is_absolute():
            fp = Path(cwd) / fp
        if not fp.is_file():
            return 0
        from .engine import ScanOptions, scan
        res = scan([str(fp)], ScanOptions(min_confidence="high"))
        try:
            rel_base = fp.resolve().relative_to(Path(cwd).resolve()).as_posix()
        except ValueError:
            rel_base = fp.name
        cache_file = _cache_path(str(payload.get("session_id", "")))
        try:
            cache = json.loads(cache_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cache = {}
        seen = set(cache.get(rel_base, []))
        seen |= _preexisting(payload, fp)
        current = []
        new = []
        for f in res.findings:
            if f.confidence != "high" or SEV_RANK.get(f.severity, 2) < SEV_RANK["major"]:
                continue
            current.append(f.fingerprint)
            if f.fingerprint not in seen:
                new.append(f)
        cache[rel_base] = sorted(set(current) | seen)
        try:
            cache_file.write_text(json.dumps(cache), encoding="utf-8")
        except OSError:
            pass
        if not new:
            return 0
        lines = [f"GreenSkill (greenscan) : {len(new)} nouveau(x) problème(s) d'éco-conception dans {rel_base} :"]
        for f in new[:_MAX_REPORTED]:
            lines.append(f"- l.{f.line} {f.rule} {f.severity} : {f.message} → {f.fix}")
        if len(new) > _MAX_REPORTED:
            lines.append(f"- … et {len(new) - _MAX_REPORTED} autre(s) (py greenscan.py {rel_base} --format brief)")
        lines.append("Corrige-les si c'est pertinent (sinon commentaire `greenskill: ignore GSxxx`).")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                                 "additionalContext": "\n".join(lines)}}, ensure_ascii=False))
    except Exception:  # a hook must never break the session
        return 0
    return 0
