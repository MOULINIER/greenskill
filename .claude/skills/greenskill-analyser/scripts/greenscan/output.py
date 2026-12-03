"""Renderers: text, brief (LLM-frugal), json (contracts §2), sarif 2.1.0, md."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import TYPE_CHECKING

from . import TOOL, VERSION, meta
from .model import Finding

if TYPE_CHECKING:
    from .engine import ScanResult

DOCS_URI = "https://github.com/greenskill/greenskill/blob/main/.claude/skills/greenskill-analyser/references/rules/{rule}.md"
_SEV_COLOR = {"blocker": "\033[1;31m", "critical": "\033[31m", "major": "\033[33m", "minor": "\033[36m", "info": "\033[37m"}
_RESET = "\033[0m"
_DIM = "\033[2m"
_BOLD = "\033[1m"


def render(result: "ScanResult", fmt: str, color: bool = False) -> str:
    if fmt == "json":
        return json.dumps(result.to_dict(), indent=2, ensure_ascii=False)
    if fmt == "sarif":
        return json.dumps(sarif(result), indent=2, ensure_ascii=False)
    if fmt == "brief":
        return brief(result)
    if fmt == "md":
        return markdown(result)
    return text(result, color)


def _one_line(s: str) -> str:
    return " ".join(s.split())


def _cov_pct(cov: dict) -> int:
    ratio = float(cov.get("ratio", 1.0))
    pct = round(ratio * 100)
    if pct == 100 and cov.get("unsupported_loc", 0) > 0:
        return 99
    if pct == 0 and cov.get("supported_loc", 0) > 0:
        return 1
    if pct == 50 and ratio < 0.5:
        return 49
    return pct


def _fmt_unsupported(by_ext: dict) -> str:
    if not by_ext:
        return ""
    items = list(by_ext.items())
    parts = [f"{ext} ({info['files']} f., {info['loc']} LOC)" for ext, info in items[:5]]
    if len(items) > 5:
        parts.append(f"+{len(items) - 5} autres")
    return ", ".join(parts)


def _coverage_line(cov: dict) -> str:
    if not cov:
        return ""
    sup = int(cov.get("supported_loc", 0))
    unsup = int(cov.get("unsupported_loc", 0))
    tot = sup + unsup
    if tot == 0:
        return "couverture : n/a (0 LOC de code)"
    pct = _cov_pct(cov)
    if unsup > 0:
        detail = _fmt_unsupported(cov.get("unsupported_by_ext") or {})
        return f"couverture : {pct} % ({sup}/{tot} LOC) - non couverts : {detail}"
    return f"couverture : 100 % ({sup}/{tot} LOC)"


def _header(result: "ScanResult") -> str:
    sc = result.score
    cov = result.coverage or {}
    if sc.get("representative", True):
        score_str = (f"score {sc.get('grade', '?')} ({sc.get('value', 0)}/100, {sc.get('debt_points', 0)} pts de dette, "
                     f"{sc.get('per_kloc', 0)}/kLOC)")
    else:
        score_str = f"score non représentatif (couverture {_cov_pct(cov)} %)"
    lines = [
        f"greenscan {VERSION} - {result.files} fichiers, {result.loc} LOC, {result.duration_ms} ms - "
        f"{score_str} - {len(result.findings)} finding(s)"
    ]
    cov_line = _coverage_line(cov)
    if cov_line:
        lines.append(cov_line)
    if result.baseline:
        b = result.baseline
        lines.append(f"baseline : {b['new']} nouveau(x), {b['fixed']} corrigé(s), {b['unchanged']} inchangé(s), "
                     f"delta score {b['score_delta']}")
    return "\n".join(lines)


def brief(result: "ScanResult") -> str:
    """Compact, token-frugal: ``## file`` then ``line RULE sev conf | message | fix`` per finding."""
    out = [_header(result)]
    by_file: dict[str, list[Finding]] = defaultdict(list)
    for f in result.findings:
        by_file[f.file].append(f)
    for file in sorted(by_file):
        out.append(f"## {file}")
        for f in sorted(by_file[file], key=lambda x: x.line):
            out.append(f"{f.file}:{f.line} {f.rule} {f.severity} {f.confidence} | {_one_line(f.message)} | "
                       f"{_one_line(f.fix)}")
    return "\n".join(out) + "\n"


def text(result: "ScanResult", color: bool = False) -> str:
    def c(code: str, s: str) -> str:
        return f"{code}{s}{_RESET}" if color else s
    out = [c(_BOLD, _header(result)), ""]
    for f in result.findings:
        sev = c(_SEV_COLOR.get(f.severity, ""), f"{f.severity:<8}")
        ctxs = []
        if f.context.get("function"):
            ctxs.append(f"fn {f.context['function']}")
        if f.context.get("loop_line"):
            ctxs.append(f"boucle l.{f.context['loop_line']}")
        if f.context.get("in_handler"):
            ctxs.append("handler")
        ctx = f" [{', '.join(ctxs)}]" if ctxs else ""
        out.append(f"{f.file}:{f.line}:{f.column}  {sev} {f.rule} ({f.confidence}){ctx}")
        out.append(f"    {f.message}")
        if f.snippet:
            out.append(c(_DIM, "    > " + f.snippet.replace("\n", "\n    > ")))
        out.append(f"    → {f.fix}")
    if not result.findings:
        out.append("Aucun problème détecté.")
    return "\n".join(out) + "\n"


def markdown(result: "ScanResult") -> str:
    sc = result.score
    cov = result.coverage or {}
    fs = result.findings
    if sc.get("representative", True):
        score_md = (f"- **Score : {sc.get('grade')} ({sc.get('value')}/100)** - dette {sc.get('debt_points')} pts "
                    f"({sc.get('per_kloc')} / kLOC)")
    else:
        score_md = (f"- **Score : non représentatif (couverture {_cov_pct(cov)} %)** - dette sur le sous-ensemble "
                    f"analysé : {sc.get('debt_points')} pts ({sc.get('per_kloc')} / kLOC)")
    out = ["# Rapport GreenSkill (greenscan)", "",
           f"- Racine : `{result.root}` - {result.files} fichiers, {result.loc} lignes de code, {result.duration_ms} ms",
           score_md]
    if cov:
        sup = int(cov.get("supported_loc", 0))
        unsup = int(cov.get("unsupported_loc", 0))
        tot = sup + unsup
        if tot == 0:
            out.append("- Couverture : n/a (0 LOC de code)")
        elif unsup > 0:
            detail = _fmt_unsupported(cov.get("unsupported_by_ext") or {})
            out.append(f"- Couverture : **{_cov_pct(cov)} %** ({sup}/{tot} LOC de code) - non couverts : {detail}")
        else:
            out.append(f"- Couverture : **100 %** ({sup}/{tot} LOC de code)")
    out.append(f"- Findings : {len(fs)}")
    if result.baseline:
        b = result.baseline
        out.append(f"- Baseline : {b['new']} nouveaux, {b['fixed']} corrigés, delta score {b['score_delta']}")
    out += ["", "## Synthèse par catégorie", "", "| Catégorie | Findings | dont high |", "|---|---:|---:|"]
    cat = Counter(f.category for f in fs)
    cat_high = Counter(f.category for f in fs if f.confidence == "high")
    for k, v in cat.most_common():
        out.append(f"| {k} | {v} | {cat_high[k]} |")
    out += ["", "## Synthèse par règle", "", "| Règle | Titre | Sévérité | Findings |", "|---|---|---|---:|"]
    rules = Counter(f.rule for f in fs)
    for rid, v in sorted(rules.items()):
        md = meta.get(rid)
        out.append(f"| {rid} | {md['title']} | {md['severity']} | {v} |")
    out += ["", "## Fichiers les plus concernés", "", "| Fichier | Findings | Impact |", "|---|---:|---:|"]
    files: dict[str, list[Finding]] = defaultdict(list)
    for f in fs:
        files[f.file].append(f)
    for file, lst in sorted(files.items(), key=lambda kv: -sum(x.impact_score() for x in kv[1]))[:10]:
        out.append(f"| `{file}` | {len(lst)} | {sum(x.impact_score() for x in lst):.1f} |")
    out += ["", "## Findings", ""]
    for f in sorted(fs, key=lambda x: -x.impact_score()):
        out.append(f"### {f.rule} - {f.title}  \n`{f.file}:{f.line}` · {f.severity} · confiance {f.confidence} · "
                   f"{f.detection}")
        out.append("")
        out.append(f"{f.message}")
        if f.snippet:
            out += ["", "```" + (f.language if f.language not in ("asset", "config") else ""), f.snippet, "```"]
        out += ["", f"**Correction :** {f.fix}", ""]
    if not fs:
        out.append("Aucun problème détecté.")
    return "\n".join(out) + "\n"


def sarif(result: "ScanResult") -> dict:
    """SARIF 2.1.0 log with rule metadata, helpUri and partialFingerprints."""
    level = {"blocker": "error", "critical": "error", "major": "warning", "minor": "note", "info": "note"}
    rule_ids = sorted({f.rule for f in result.findings})
    rules = []
    for rid in rule_ids:
        md = meta.get(rid)
        rules.append({
            "id": rid, "name": rid,
            "shortDescription": {"text": md["title"]},
            "fullDescription": {"text": md["title_en"]},
            "help": {"text": md["fix"] or md["title"]},
            "helpUri": DOCS_URI.format(rule=rid),
            "defaultConfiguration": {"level": level.get(md["severity"], "warning")},
            "properties": {"category": md["category"], "tags": ["eco-design", "green-code", md["category"]],
                           "precision": "high" if md["detection"] == "static" else "medium"},
        })
    index = {rid: i for i, rid in enumerate(rule_ids)}
    results = []
    for f in result.findings:
        results.append({
            "ruleId": f.rule, "ruleIndex": index[f.rule], "level": level.get(f.severity, "warning"),
            "message": {"text": f"{f.message} - {f.fix}"},
            "locations": [{"physicalLocation": {
                "artifactLocation": {"uri": f.file, "uriBaseId": "%SRCROOT%"},
                "region": {"startLine": f.line, "startColumn": max(1, f.column), "endLine": f.end_line or f.line,
                           "snippet": {"text": f.snippet}}}}],
            "partialFingerprints": {"greenscan/v1": f.fingerprint},
            "properties": {"confidence": f.confidence, "detection": f.detection, "category": f.category,
                           "context": f.context},
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": TOOL, "version": VERSION, "semanticVersion": VERSION,
                                "informationUri": "https://github.com/greenskill/greenskill", "rules": rules}},
            "originalUriBaseIds": {"%SRCROOT%": {"uri": Path(result.root).resolve().as_uri() + "/"}},
            "results": results,
            "properties": {"score": result.score, "coverage": result.coverage},
        }],
    }


def explain_rule(rid: str) -> str:
    """``--explain``: rules.json entry + the reference markdown if the skill ships one."""
    rules = meta.all_rules()
    from .registry import rule_matrix
    matrix = rule_matrix()
    if rid not in rules and rid not in matrix:
        return f"Règle inconnue : {rid}\n"
    md = meta.get(rid)
    lines = [f"{rid} - {md['title']} ({md['title_en']})",
             f"catégorie {md['category']} · sévérité {md['severity']} · détection {md['detection']}",
             f"langages (KB) : {', '.join(md['languages']) or '-'}",
             f"langages implémentés par greenscan : {', '.join(matrix.get(rid, [])) or '-'}",
             f"impact : {md['impact']}", "", f"Correction : {md['fix']}"]
    refs = {k: v for k, v in md["refs"].items() if v}
    if refs:
        lines.append("Références : " + "; ".join(f"{k}: {', '.join(v)}" for k, v in refs.items()))
    ref_md = Path(__file__).resolve().parent.parent.parent / "references" / "rules" / f"{rid}.md"
    if ref_md.is_file():
        lines += ["", "-" * 72, ref_md.read_text(encoding="utf-8", errors="replace")]
    return "\n".join(lines) + "\n"
