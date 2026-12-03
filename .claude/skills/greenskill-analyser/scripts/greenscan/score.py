"""Eco-design debt score and A-G grade.

Formula
-------
* Each finding weighs ``severity_weight × confidence_weight`` debt points
  (blocker 10, critical 6, major 3, minor 1, info 0.25) × (high 1.0, medium 0.6, low 0.3).
* ``per_kloc = debt_points / max(kLOC, 1)`` - normalised by non-blank lines of scanned code; the 1 kLOC
  floor keeps a single small file from being graded G for one finding.
* ``value = 100 × exp(-per_kloc / 20)`` (0 debt → 100; 20 points/kLOC → 36.8).
* Grade: A ≥ 90 > B ≥ 75 > C ≥ 60 > D ≥ 45 > E ≥ 30 > F ≥ 15 > G.
* Representativeness: if less than 50 % of the source code LOC in scope is in languages supported by the
  scanner, ``representative`` is ``false`` and text/brief/md reports suppress the bare grade.

Interpretation: ~3 high-confidence *major* findings per kLOC still gives A; one per 100 lines gives E.
"""
from __future__ import annotations

import math

from .model import CONF_WEIGHT, SEV_WEIGHT, Finding

GRADES: tuple[tuple[float, str], ...] = ((90, "A"), (75, "B"), (60, "C"), (45, "D"), (30, "E"), (15, "F"), (0, "G"))
DECAY = 20.0
MIN_COVERAGE_RATIO = 0.5


def debt_of(f: Finding) -> float:
    return SEV_WEIGHT.get(f.severity, 3.0) * CONF_WEIGHT.get(f.confidence, 0.6)


def grade_of(value: float) -> str:
    for threshold, g in GRADES:
        if value >= threshold:
            return g
    return "G"


def compute(findings: list[Finding], loc: int, coverage_ratio: float | None = None) -> dict:
    """Return ``{"grade", "value", "debt_points", "per_kloc", "representative"}`` (contracts §2)."""
    debt = sum(debt_of(f) for f in findings)
    kloc = max(loc / 1000.0, 1.0)
    per_kloc = debt / kloc
    value = 100.0 * math.exp(-per_kloc / DECAY)
    representative = True if coverage_ratio is None else coverage_ratio >= MIN_COVERAGE_RATIO
    return {"grade": grade_of(value), "value": round(value, 1), "debt_points": round(debt, 1),
            "per_kloc": round(per_kloc, 2), "representative": representative}


def explain() -> str:
    """Human readable explanation (``--explain-score``)."""
    return (__doc__ or "").strip() + "\n"
