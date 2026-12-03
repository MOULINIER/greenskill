"""Mesure de greenscan sur les micro-cas, les pièges et les applications."""

from __future__ import annotations

import argparse
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _common import EVAL, ROOT, SCANNER, context, language_for, load_toml
from _common import markdown_cell, pct, relative_name, scan, scanner_json, write_json


@dataclass(frozen=True)
class Expected:
    rule: str
    language: str
    file: str
    line: int
    detection: str = "static"

    @property
    def key(self) -> tuple[str, str]:
        return self.rule, self.file


def expectations(rows: list[dict[str, Any]], base: Path,
                 language: str | None = None) -> list[Expected]:
    result = []
    for row in rows:
        file = relative_name(row["file"], base)
        line = row["line"]
        rule = row["rule"]
        if type(line) is not int or line < 1 or not isinstance(rule, str):
            raise ValueError(f"vérité terrain invalide : {row}")
        if not (base / file).is_file():
            raise ValueError(f"fichier attendu absent : {file}")
        result.append(Expected(rule, language or language_for(file, base), file, line,
                               row.get("detection", "static")))
    return result


def match(expect: list[Expected], findings: list[dict[str, Any]]) -> dict[int, int]:
    """Appariement un-à-un maximal à ±2 lignes, à règle et fichier identiques."""
    groups: dict[tuple[str, str], list[int]] = defaultdict(list)
    for index, finding in enumerate(findings):
        groups[finding["rule"], finding["file"]].append(index)
    for group in groups.values():
        group.sort(key=lambda i: findings[i]["line"], reverse=True)
    pairs = {}
    for index in sorted(range(len(expect)), key=lambda i: expect[i].line):
        item = expect[index]
        group = groups.get(item.key, [])
        while group and findings[group[-1]]["line"] < item.line - 2:
            group.pop()
        if group and findings[group[-1]]["line"] <= item.line + 2:
            pairs[index] = group.pop()
    return pairs


def ratio(numerator: int | float, denominator: int | float) -> float | None:
    return numerator / denominator if denominator else None


def metrics(counts: Counter[str]) -> dict[str, Any]:
    tp, fp, fn = counts["TP"], counts["FP"], counts["FN"]
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": ratio(tp, tp + fp), "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
    }


class Evaluation:
    def __init__(self, dataset: Path, scanner: Path) -> None:
        self.dataset, self.scanner = dataset, scanner
        self.matrix: dict[str, list[str]] | None = None
        self.counts: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
        self.coverage: Counter[tuple[str, str]] = Counter()
        self.unclassified: Counter[tuple[str, str]] = Counter()
        self.traps: Counter[str] = Counter()
        self.other: dict[str, Counter[str]] = defaultdict(Counter)
        self.issues: list[dict[str, Any]] = []
        self.problems: list[dict[str, str]] = []
        self.stats: Counter[str] = Counter()
        self.apps: dict[str, Any] = {}

    def add_problem(self, target: Path | str, error: Exception | str) -> None:
        self.problems.append({"target": str(target), "error": str(error)})

    def find(self, path: Path) -> list[dict[str, Any]]:
        result = scan(path, self.scanner)
        self.stats["scans"] += 1
        self.stats["elapsed_ms"] += result["elapsed_ms"]
        for key in ("files", "loc", "duration_ms"):
            self.stats[key] += result["stats"].get(key, 0) or 0
        return result["findings"]

    def record(self, kind: str, area: str, base: Path, item: Expected,
               snippet: str = "") -> None:
        self.counts[item.rule, item.language][kind] += 1
        if kind != "TP":
            self.issues.append({
                "type": kind, "area": area, "rule": item.rule,
                "language": item.language, "target": base.relative_to(self.dataset).as_posix(),
                "file": item.file, "line": item.line,
                "snippet": context(base / item.file, item.line, 2) or snippet,
            })

    def support(self, item: Expected) -> bool:
        if self.matrix is None:
            self.unclassified[item.rule, item.language] += 1
            return False
        if item.language not in self.matrix.get(item.rule, []):
            self.coverage[item.rule, item.language] += 1
            return False
        return True

    def score_expected(self, area: str, base: Path, expect: list[Expected],
                       pairs: dict[int, int]) -> set[int]:
        supported = set()
        for index, item in enumerate(expect):
            if self.support(item):
                supported.add(index)
                self.record("TP" if index in pairs else "FN", area, base, item)
        return supported

    def record_fp(self, area: str, base: Path, finding: dict[str, Any],
                  language: str | None = None) -> None:
        item = Expected(finding["rule"], language or finding.get("language")
                        or language_for(finding["file"], base), finding["file"], finding["line"])
        self.record("FP", area, base, item, finding.get("snippet", ""))

    def case(self, base: Path) -> None:
        meta = load_toml(base / "case.toml")
        expected = expectations(meta["expected"], base, meta["language"])
        good_files = {p.name for p in base.iterdir()
                      if p.is_file() and p.name.lower().startswith("good.")}
        if not expected or not good_files:
            raise ValueError("attentes ou fichier good absents")
        # Tout ce qui figure dans les attentes appartient au côté bad.
        bad_files = {item.file for item in expected}
        findings = self.find(base)
        bad = [f for f in findings if f["file"] in bad_files]
        pairs = match(expected, bad)
        self.score_expected("bad", base, expected, pairs)
        matched = set(pairs.values())
        for i, finding in enumerate(bad):
            if i not in matched:
                self.record_fp("bad", base, finding, meta["language"])
        for finding in findings:
            if finding["file"] in bad_files:
                continue
            if finding["file"] in good_files:
                if finding["rule"] == meta["rule"]:
                    self.record_fp("good", base, finding, meta["language"])
                else:
                    self.other["good"][finding["rule"]] += 1
            else:
                self.other["case_annex"][finding["rule"]] += 1
        self.stats["cases"] += 1

    def trap(self, base: Path) -> None:
        meta = load_toml(base / "case.toml")
        targeted = set(meta["trap_for"])
        if not targeted or not all(isinstance(rule, str) for rule in targeted):
            raise ValueError("trap_for absent ou invalide")
        if not any(p.is_file() and p.name.lower() not in ("case.toml", "readme.md")
                   for p in base.iterdir()):
            raise ValueError("code du piège absent")
        findings = self.find(base)
        self.traps["total"] += 1
        triggered = False
        for finding in findings:
            if finding["rule"] in targeted:
                self.record_fp("trap", base, finding, meta.get("language", base.parent.name))
                self.traps["targeted_findings"] += 1
                triggered = True
            else:
                self.other["trap"][finding["rule"]] += 1
                self.traps["other_findings"] += 1
        self.traps["triggered"] += int(triggered)

    def app(self, base: Path) -> None:
        expected = expectations(load_toml(base / "GROUND_TRUTH.toml")["smell"], base)
        if not expected or not (base / "src").is_dir():
            raise ValueError("vérité terrain ou src absent")
        findings = self.find(base / "src")
        for finding in findings:
            finding["file"] = "src/" + finding["file"]
        pairs = match(expected, findings)
        supported = self.score_expected("app", base, expected, pairs)
        matched = set(pairs.values())
        for index, finding in enumerate(findings):
            if index not in matched:
                self.other["app"][finding["rule"]] += 1
        groups = {}
        for name in ("static", "all"):
            group = {i for i, item in enumerate(expected)
                     if name == "all" or item.detection == name}
            eligible = group & supported
            hits = set(pairs)
            groups[name] = {
                "total": len(group), "detected": len(group & hits),
                "coverage": ratio(len(group & hits), len(group)),
                "implemented": len(eligible), "detected_implemented": len(eligible & hits),
                "recall": ratio(len(eligible & hits), len(eligible)),
            }
        self.apps[base.name] = groups

    def run(self) -> dict[str, Any]:
        try:
            matrix = scanner_json("--list-rules", scanner=self.scanner)
            if not all(isinstance(languages, list) and all(isinstance(lang, str)
                       for lang in languages) for languages in matrix.values()):
                raise ValueError("matrice attendue : règle → liste de langages")
            self.matrix = matrix
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            self.add_problem("--list-rules", error)
        for name, evaluate in (("cases", self.case), ("traps", self.trap), ("apps", self.app)):
            parent = self.dataset / name
            paths = [p for p in parent.glob("*" if name == "apps" else "*/*")
                     if p.is_dir() and not p.name.startswith(".")]
            if not paths:
                self.add_problem(parent, "aucune cible disponible")
            if not self.scanner.is_file():
                continue
            for path in sorted(paths):
                try:
                    evaluate(path)
                except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
                    self.add_problem(path, error)
        return self.report()

    def report(self) -> dict[str, Any]:
        rules: dict[str, Counter[str]] = defaultdict(Counter)
        languages: dict[str, Counter[str]] = defaultdict(Counter)
        total: Counter[str] = Counter()
        for (rule, language), counts in self.counts.items():
            rules[rule].update(counts)
            languages[language].update(counts)
            total.update(counts)
        app_total = {}
        for group in ("static", "all"):
            totals = {key: sum(app[group][key] for app in self.apps.values())
                      for key in ("total", "detected", "implemented", "detected_implemented")}
            app_total[group] = {
                **totals, "coverage": ratio(totals["detected"], totals["total"]),
                "recall": ratio(totals["detected_implemented"], totals["implemented"]),
            }
        implemented = (
            {rule: sorted(langs) for rule, langs in sorted(self.matrix.items())}
            if self.matrix is not None else None
        )
        return {
            "overall": metrics(total),
            "by_rule": {key: metrics(value) for key, value in sorted(rules.items())},
            "by_language": {key: metrics(value) for key, value in sorted(languages.items())},
            "by_rule_language": [
                {"rule": key[0], "language": key[1], **metrics(value)}
                for key, value in sorted(self.counts.items())
            ],
            "implemented": implemented,
            "llm_only_coverage": coverage_rows(self.coverage),
            "unknown_coverage": coverage_rows(self.unclassified),
            "traps": {"total": 0, "triggered": 0, "targeted_findings": 0,
                      "other_findings": 0, **self.traps,
                      "false_positive_rate": ratio(self.traps["triggered"], self.traps["total"])},
            "other_findings": {
                key: dict(sorted(value.items())) for key, value in sorted(self.other.items())
            },
            "apps": {"overall": app_total, "by_app": dict(sorted(self.apps.items()))},
            "stats": {
                "scans": int(self.stats["scans"]),
                "cases": int(self.stats["cases"]),
                "files": int(self.stats["files"]),
                "loc": int(self.stats["loc"]),
            },
            "issues": self.issues, "problems": self.problems,
        }

    def throughput(self) -> dict[str, Any]:
        seconds = self.stats["duration_ms"] / 1000
        wall_seconds = self.stats["elapsed_ms"] / 1000
        return {
            "scans": int(self.stats["scans"]),
            "cases": int(self.stats["cases"]),
            "files": int(self.stats["files"]),
            "loc": int(self.stats["loc"]),
            "duration_ms": self.stats["duration_ms"],
            "elapsed_ms": self.stats["elapsed_ms"],
            "files_per_s": ratio(self.stats["files"], seconds),
            "loc_per_s": ratio(self.stats["loc"], seconds),
            "files_per_s_wall": ratio(self.stats["files"], wall_seconds),
            "loc_per_s_wall": ratio(self.stats["loc"], wall_seconds),
        }


def coverage_rows(counts: Counter[tuple[str, str]]) -> list[dict[str, Any]]:
    return [{"rule": rule, "language": language, "expected": count}
            for (rule, language), count in sorted(counts.items())]


def summary(data: dict[str, Any]) -> str:
    lines = ["# Évaluation de greenscan", ""]
    if data["implemented"] == {}:
        lines += ["La matrice règle-langage du scanner est vide. Le rappel est indisponible.", ""]
    for title, group in (("Global", {"Total": data["overall"]}),
                         ("Par règle", data["by_rule"]), ("Par langage", data["by_language"])):
        lines += [f"## {title}", "", "| Groupe | VP | FP | FN | Précision | Rappel | F1 |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
        for key, m in group.items():
            lines.append(f"| {key} | {m['tp']} | {m['fp']} | {m['fn']} | "
                         f"{pct(m['precision'])} | {pct(m['recall'])} | {pct(m['f1'])} |")
        lines.append("")
    traps = data["traps"]
    other = data["other_findings"]
    lines += ["## Pièges", "",
              "| Pièges évalués | Pièges déclenchés | Taux | Findings ciblés | Autres findings |",
              "|---:|---:|---:|---:|---:|",
              f"| {traps['total']} | {traps['triggered']} | {pct(traps['false_positive_rate'])} | "
              f"{traps['targeted_findings']} | {traps['other_findings']} |", "",
              f"Autres findings dans good et applications, respectivement "
              f"{sum(other.get('good', {}).values())} et {sum(other.get('app', {}).values())}.", "",
              "## Applications", "",
              "| Application | Défauts | Détectés / semés | Rappel sur paires implémentées |",
              "|---|---|---|---|"]
    for name, groups in {"Total": data["apps"]["overall"], **data["apps"]["by_app"]}.items():
        for group, m in groups.items():
            label = "Statiques" if group == "static" else "Tous"
            lines.append(f"| {markdown_cell(name)} | {label} | {m['detected']}/{m['total']} "
                         f"({pct(m['coverage'])}) | {m['detected_implemented']}/{m['implemented']} "
                         f"({pct(m['recall'])}) |")
    for title, key in (("Couverture LLM-only", "llm_only_coverage"),
                       ("Couverture indéterminée", "unknown_coverage")):
        if data[key]:
            lines += ["", f"## {title}", "", "| Règle | Langage | Attentes |", "|---|---|---:|"]
            lines += [f"| {row['rule']} | {row['language']} | {row['expected']} |"
                      for row in data[key]]
    stats = data["stats"]
    lines += [
        "", "## Volume", "",
        "| Analyses | Cas | Fichiers | LOC |",
        "|---:|---:|---:|---:|",
        f"| {stats['scans']} | {stats['cases']} | {stats['files']} | {stats['loc']} |",
        "",
        "Le débit local (dépendant de la machine) est écrit dans `throughput.local.json` (non suivi par Git).",
    ]
    if data["problems"]:
        lines += ["", "## Cibles indisponibles ou en échec", ""]
        lines += [f"- {p['target']} : {p['error']}" for p in data["problems"]]
    return "\n".join(lines) + "\n"


def errors_report(issues: list[dict[str, Any]]) -> str:
    lines = ["# Faux positifs et faux négatifs de greenscan", ""]
    for item in issues:
        lines += [f"## {item['type']} {item['rule']} · {item['area']} · "
                  f"{item['target']}/{item['file']}:{item['line']}", ""]
        if item["snippet"]:
            lines += ["    " + line for line in item["snippet"].splitlines()]
            lines.append("")
    if not issues:
        lines += ["Aucun écart comptabilisé. Consulter le rapport pour les cibles indisponibles.", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "dataset")
    parser.add_argument("--scanner", type=Path, default=SCANNER)
    parser.add_argument("--output", type=Path, default=EVAL / "results")
    args = parser.parse_args()
    evaluation = Evaluation(args.dataset.resolve(), args.scanner.resolve())
    data = evaluation.run()
    throughput = evaluation.throughput()
    write_json(args.output / "scanner_eval.json", data)
    write_json(args.output / "throughput.local.json", throughput)
    (args.output / "scanner_eval.md").write_text(summary(data), encoding="utf-8")
    (args.output / "scanner_errors.md").write_text(errors_report(data["issues"]), encoding="utf-8")
    print(f"{args.output} : {data['stats'].get('scans', 0)} analyses, "
          f"{len(data['problems'])} cibles indisponibles ou en échec.")


if __name__ == "__main__":
    main()
