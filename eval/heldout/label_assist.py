"""Présente les findings à étiqueter et résume les verdicts déposés dans le TOML."""

from __future__ import annotations

import argparse
import json
import math
import tomllib
from collections import Counter
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
VERDICTS = {"", "tp", "fp", "debatable"}


def wilson(successes: int, n: int, z: float = 1.959963984540054) -> tuple[float, float] | None:
    if not n:
        return None
    p = successes / n
    denominator = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / denominator
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
    return max(0.0, mid - margin), min(1.0, mid + margin)


def summarize(samples: list[dict[str, Any]]) -> dict[str, Any]:
    counts = Counter(sample.get("verdict", "") for sample in samples)
    n = counts["tp"] + counts["fp"]
    return {"total": len(samples), "tp": counts["tp"], "fp": counts["fp"],
            "debatable": counts["debatable"], "unlabeled": counts[""],
            "precision": counts["tp"] / n if n else None, "wilson_95": wilson(counts["tp"], n)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, default=HERE / "labels.toml")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--summary", action="store_true")
    mode.add_argument("--json", action="store_true", help="résumé en JSON")
    args = parser.parse_args()
    samples = []
    if args.labels.is_file():
        with args.labels.open("rb") as stream:
            samples = tomllib.load(stream).get("sample", [])
    for index, sample in enumerate(samples, 1):
        if sample.get("verdict", "") not in VERDICTS:
            parser.error(f"verdict invalide pour l'entrée {index}")
    result = summarize(samples)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.summary:
        print(f"{result['total']} findings · {result['tp']} VP · {result['fp']} FP · "
              f"{result['debatable']} discutables · {result['unlabeled']} sans verdict.")
        if result["wilson_95"] is not None:
            low, high = result["wilson_95"]
            print(f"Précision échantillonnée {result['precision']:.1%} "
                  f"(Wilson à 95 % [{low:.1%}, {high:.1%}]).")
        else:
            print("Précision indisponible en l’absence de verdicts tp ou fp.")
    else:
        print(f"{result['unlabeled']} findings à renseigner dans {args.labels}.")
        for index, item in enumerate(samples, 1):
            if not item.get("verdict"):
                print(f"\n[{index}] {item['repo']}/{item['file']}:{item['line']} - {item['rule']}")
                print(item["snippet"])


if __name__ == "__main__":
    main()
