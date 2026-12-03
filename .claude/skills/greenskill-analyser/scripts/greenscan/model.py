"""Core data model: findings, severity and confidence scales, fingerprints."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Any

SEVERITIES: tuple[str, ...] = ("info", "minor", "major", "critical", "blocker")
SEV_RANK: dict[str, int] = {s: i for i, s in enumerate(SEVERITIES)}
CONFIDENCES: tuple[str, ...] = ("low", "medium", "high")
CONF_RANK: dict[str, int] = {c: i for i, c in enumerate(CONFIDENCES)}

#: Debt weight of one finding per severity (used by :mod:`greenscan.score` and ``--top``).
SEV_WEIGHT: dict[str, float] = {"blocker": 10.0, "critical": 6.0, "major": 3.0, "minor": 1.0, "info": 0.25}
#: Multiplier applied according to the detector's confidence.
CONF_WEIGHT: dict[str, float] = {"high": 1.0, "medium": 0.6, "low": 0.3}

CATEGORIES: tuple[str, ...] = ("cpu", "memory", "io", "network", "db", "frontend", "idle", "infra", "ai")

_WS = re.compile(r"\s+")


def sev_rank(sev: str) -> int:
    """Rank of a severity (unknown → ``major``)."""
    return SEV_RANK.get(sev, SEV_RANK["major"])


def conf_rank(conf: str) -> int:
    """Rank of a confidence level (unknown → ``medium``)."""
    return CONF_RANK.get(conf, 1)


@dataclass
class Finding:
    """One detected anti-pattern occurrence (serialised as contracts §2)."""

    rule: str
    file: str
    line: int
    language: str = ""
    column: int = 1
    end_line: int | None = None
    message: str = ""
    fix: str = ""
    confidence: str = "high"
    detection: str = "static"
    severity: str = ""
    title: str = ""
    category: str = ""
    snippet: str = ""
    impact: dict[str, int] = field(default_factory=dict)
    refs: dict[str, list[str]] = field(default_factory=dict)
    context: dict[str, Any] = field(default_factory=dict)
    fingerprint: str = ""

    def compute_fingerprint(self) -> str:
        """``sha1(rule|file|snippet-without-whitespace)`` - no line number, stable across edits."""
        raw = f"{self.rule}|{self.file}|{_WS.sub('', self.snippet)}"
        self.fingerprint = hashlib.sha1(raw.encode("utf-8", "replace")).hexdigest()
        return self.fingerprint

    def impact_score(self) -> float:
        """Ranking score used by ``--top``.

        ``severity weight × confidence weight × (1 + loop depth) × (2 if in a request handler)``.
        """
        depth = int(self.context.get("loop_depth", 0) or 0)
        score = SEV_WEIGHT.get(self.severity, 3.0) * CONF_WEIGHT.get(self.confidence, 0.6) * (1 + depth)
        if self.context.get("in_handler"):
            score *= 2
        return score

    def to_dict(self) -> dict[str, Any]:
        """JSON representation following contracts §2 (key order preserved)."""
        return {
            "rule": self.rule,
            "title": self.title,
            "category": self.category,
            "severity": self.severity,
            "confidence": self.confidence,
            "language": self.language,
            "file": self.file,
            "line": self.line,
            "end_line": self.end_line if self.end_line is not None else self.line,
            "column": self.column,
            "message": self.message,
            "snippet": self.snippet,
            "fix": self.fix,
            "impact": self.impact,
            "refs": self.refs,
            "detection": self.detection,
            "context": self.context,
            "fingerprint": self.fingerprint,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Finding":
        """Rebuild a finding from its JSON form (used by ``--baseline``)."""
        f = cls(rule=str(d.get("rule", "")), file=str(d.get("file", "")), line=int(d.get("line", 1) or 1))
        for key in ("language", "column", "end_line", "message", "fix", "confidence", "detection", "severity",
                    "title", "category", "snippet", "impact", "refs", "context", "fingerprint"):
            if key in d and d[key] is not None:
                setattr(f, key, d[key])
        return f
