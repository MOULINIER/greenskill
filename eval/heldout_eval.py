"""Analyse du corpus public tenu à l'écart et tirage pour revue manuelle."""

from __future__ import annotations

import argparse
import json
import random
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from _common import EVAL, SCANNER, context, load_toml, markdown_cell, scan, write_json
from heldout.fetch import REPO_URL
from heldout.loc import EXCLUDED_DIRS, EXCLUDED_FILES

SEED = 20261203
RULE_CAP = 5


def sample_findings(repos: dict[str, list[dict[str, Any]]], size: int,
                    seed: int = SEED) -> list[tuple[str, dict[str, Any]]]:
    rng = random.Random(seed)
    buckets: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for repo, findings in sorted(repos.items()):
        by_rule: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for finding in sorted(findings, key=lambda f: (f["rule"], f["file"], f["line"],
                                                       f.get("column", 0), f.get("snippet", ""))):
            by_rule[finding["rule"]].append(finding)
        for group in by_rule.values():
            rng.shuffle(group)
        buckets[repo] = by_rule
    names = list(buckets)
    picked: list[tuple[str, dict[str, Any]]] = []
    counts: Counter[str] = Counter()
    while len(picked) < size:
        rng.shuffle(names)
        before = len(picked)
        for repo in names:
            rules = [rule for rule, pool in buckets[repo].items()
                     if pool and counts[rule] < RULE_CAP]
            if rules:
                # Balance les règles globalement à l'intérieur d'un tour des dépôts.
                least = min(counts[rule] for rule in rules)
                chosen = rng.choice([rule for rule in rules if counts[rule] == least])
                picked.append((repo, buckets[repo][chosen].pop()))
                counts[chosen] += 1
                if len(picked) == size:
                    break
        if len(picked) == before:
            break
    return picked


def identity(row: dict[str, Any]) -> tuple[str, str, int, str, str]:
    return row["repo"], row["file"], row["line"], row["rule"], row["snippet"]


def save_labels(path: Path, root: Path, picked: list[tuple[str, dict[str, Any]]],
                existing: list[dict[str, Any]]) -> None:
    prior = {identity(row): row for row in existing}
    lines = ["# Échantillon de greenscan. Renseigner verdict (tp, fp, debatable) et comment.",
             f"seed = {SEED}", f"max_per_rule = {RULE_CAP}", ""]
    for repo, finding in picked:
        file, line = finding["file"], finding["line"]
        row = {
            "repo": repo, "file": file, "line": line, "rule": finding["rule"],
            "snippet": context(root / repo / file, line) or finding.get("snippet", ""),
        }
        old = prior.get(identity(row), {})
        row.update(verdict=old.get("verdict", ""), comment=old.get("comment", ""))
        lines += ["[[sample]]", *(f"{key} = {json.dumps(value, ensure_ascii=False)}"
                                  for key, value in row.items()), ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def breakdown(findings: list[dict[str, Any]], key: str) -> dict[str, int]:
    return dict(sorted(Counter(f.get(key, "inconnu") for f in findings).items()))


def evaluate(root: Path, scanner: Path,
             manifest: Path) -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]]]:
    data: dict[str, Any] = {"repos": {}, "problems": []}
    found = {}
    excludes = {}
    if manifest.is_file():
        try:
            for entry in load_toml(manifest).get("repos", []):
                if match := REPO_URL.fullmatch(entry["url"]):
                    excludes["__".join(match.groups())] = tuple(entry.get("exclude", []))
        except (OSError, ValueError, TypeError, KeyError) as error:
            data["problems"].append({"repo": "manifeste", "error": str(error)})
    repos = sorted(p for p in root.glob("*") if p.is_dir() and not p.name.startswith("."))
    if not repos:
        data["problems"].append({"repo": "-", "error": f"Aucun dépôt disponible dans {root}"})
    for repo in repos:
        try:
            exclude = (*sorted(EXCLUDED_DIRS), *EXCLUDED_FILES, *excludes.get(repo.name, ()))
            result = scan(repo, scanner, exclude=exclude)
            findings = result["findings"]
            loc = result["stats"].get("loc", 0)
            data["repos"][repo.name] = {
                "files": result["stats"].get("files", 0), "loc": loc, "exclude": list(exclude),
                "findings": len(findings),
                "findings_per_kloc": len(findings) * 1000 / loc if loc else None,
                **{f"by_{key}": breakdown(findings, key)
                   for key in ("rule", "category", "severity")},
            }
            found[repo.name] = findings
        except (OSError, ValueError, TypeError, subprocess.SubprocessError) as error:
            data["problems"].append({"repo": repo.name, "error": str(error)})
    counts: Counter[str] = Counter()
    for row in data["repos"].values():
        counts.update(row["by_rule"])
    data["top_rules"] = [{"rule": rule, "count": n} for rule, n in counts.most_common(10)]
    return data, found


def report(data: dict[str, Any]) -> str:
    lines = ["# Corpus public tenu à l’écart", "",
             "| Dépôt | Fichiers | LOC | Findings | Findings/kLOC |",
             "|---|---:|---:|---:|---:|"]
    for repo, row in data["repos"].items():
        density = row["findings_per_kloc"]
        number = "-" if density is None else f"{density:.2f}"
        lines.append(f"| {markdown_cell(repo)} | {row['files']} | {row['loc']} | "
                     f"{row['findings']} | {number} |")
    lines += ["", "## Règles les plus signalées", "", "| Règle | Findings |", "|---|---:|"]
    lines += [f"| {row['rule']} | {row['count']} |" for row in data["top_rules"]]
    for repo, row in data["repos"].items():
        lines += ["", f"## {repo}", "", "| Axe | Valeur | Findings |", "|---|---|---:|"]
        for name, key in (("Règle", "rule"), ("Catégorie", "category"), ("Sévérité", "severity")):
            for value, count in row["by_" + key].items():
                lines.append(f"| {name} | {markdown_cell(value)} | {count} |")
    lines += ["", "## Échantillon", "", f"{data['sample']['count']} findings dans `labels.toml`. "
              f"Graine {SEED}, au plus {RULE_CAP} findings par règle."]
    if data["problems"]:
        lines += ["", "## Dépôts indisponibles ou en échec", ""]
        lines += [f"- {p['repo']} - {p['error']}" for p in data["problems"]]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repos", type=Path, default=EVAL / "heldout/repos")
    parser.add_argument("--scanner", type=Path, default=SCANNER)
    parser.add_argument("--manifest", type=Path, help="manifeste à côté de repos/ par défaut")
    parser.add_argument("--output", type=Path, default=EVAL / "results")
    parser.add_argument("--labels", type=Path, default=EVAL / "heldout/labels.toml")
    parser.add_argument("--size", type=int, default=60)
    parser.add_argument("--resample", action="store_true", help="renouveler l'échantillon existant")
    args = parser.parse_args()
    if args.size < 1:
        parser.error("--size doit être positif")
    manifest = args.manifest or args.repos.parent / "manifest.toml"
    data, found = evaluate(args.repos.resolve(), args.scanner.resolve(), manifest.resolve())
    existing = load_toml(args.labels).get("sample", []) if args.labels.is_file() else []
    sample_count = len(existing)
    if found and (not existing or args.resample):
        picked = sample_findings(found, args.size)
        if picked or not args.labels.is_file():
            save_labels(args.labels, args.repos.resolve(), picked, existing)
            sample_count = len(picked)
    data["sample"] = {"seed": SEED, "max_per_rule": RULE_CAP, "count": sample_count}
    write_json(args.output / "heldout_eval.json", data)
    (args.output / "heldout_eval.md").write_text(report(data), encoding="utf-8")
    print(f"{args.output} - {len(found)} dépôts analysés, {sample_count} findings à étiqueter.")


if __name__ == "__main__":
    main()
