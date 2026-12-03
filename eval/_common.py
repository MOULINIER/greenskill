"""Entrées et sorties communes aux harnais d'évaluation."""

from __future__ import annotations

import json
import subprocess
import sys
import time
import tomllib
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "eval"
SCANNER = ROOT / ".claude/skills/greenskill-analyser/scripts/greenscan.py"

LANGUAGES = {
    ".py": "python", ".pyw": "python", ".js": "javascript", ".mjs": "javascript",
    ".cjs": "javascript", ".jsx": "javascript", ".vue": "html",
    ".svelte": "html", ".astro": "html", ".ts": "typescript",
    ".mts": "typescript", ".cts": "typescript", ".tsx": "typescript", ".java": "java",
    ".cs": "csharp", ".cshtml": "csharp", ".razor": "csharp", ".go": "go",
    ".rs": "rust", ".php": "php", ".sql": "sql", ".html": "html",
    ".htm": "html", ".twig": "php", ".css": "css", ".scss": "css", ".sass": "css",
    ".less": "css",
}


def language_for(file: str) -> str:
    path = Path(file)
    if (path.name.lower() in ("dockerfile", "containerfile")
            or path.name.lower().startswith("dockerfile.") or path.suffix.lower() == ".dockerfile"):
        return "dockerfile"
    return LANGUAGES.get(path.suffix.lower(), "asset")


def command(args: list[str], cwd: Path, timeout: float = 180, *,
            env: dict[str, str] | None = None,
            check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        args, cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True,
        encoding="utf-8", errors="replace", timeout=timeout,
    )
    if check and result.returncode:
        detail = (result.stderr.strip() or result.stdout.strip())[-1200:]
        raise ValueError(f"{Path(args[0]).name} (code {result.returncode}) : {detail}")
    return result


def scanner_json(*args: str, scanner: Path = SCANNER,
                 cwd: Path = ROOT) -> dict[str, Any]:
    result = command([sys.executable, str(scanner), *args, "--format", "json"], cwd)
    data = json.loads(result.stdout)
    if not isinstance(data, dict):
        raise ValueError("objet JSON attendu en sortie de greenscan")
    return data


def scan(path: Path, scanner: Path = SCANNER, *, exclude: tuple[str, ...] = ()) -> dict[str, Any]:
    # Un seul répertoire par appel assure un seul espace de chemins relatifs.
    # L'appel depuis la cible donne aussi le même résultat si le scanner utilise cwd.
    start = time.perf_counter()
    options = [item for glob in exclude for item in ("--exclude", glob)]
    data = scanner_json(str(path), *options, scanner=scanner, cwd=path)
    if not isinstance(data.get("findings"), list) or not isinstance(data.get("stats"), dict):
        raise ValueError("réponse greenscan sans findings ou stats")
    for finding in data["findings"]:
        if (not isinstance(finding, dict) or not isinstance(finding.get("file"), str)
                or not isinstance(finding.get("rule"), str)
                or not isinstance(finding.get("line"), int)):
            raise ValueError("finding greenscan sans fichier, règle ou ligne valide")
        finding["file"] = relative_name(finding["file"], path)
    data["elapsed_ms"] = (time.perf_counter() - start) * 1000
    return data


def relative_name(file: str, root: Path) -> str:
    path = Path(file.replace("\\", "/"))
    if path.is_absolute():
        return path.resolve().relative_to(root.resolve()).as_posix()
    if ".." in path.parts:
        raise ValueError(f"chemin hors de la cible : {file}")
    return path.as_posix()


def load_toml(path: Path) -> dict[str, Any]:
    with path.open("rb") as stream:
        return tomllib.load(stream)


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def context(path: Path, line: int, radius: int = 3) -> str:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    first, last = max(1, line - radius), min(len(lines), line + radius)
    return "\n".join(f"{n:>5} {'>' if n == line else ' '} {lines[n - 1]}"
                     for n in range(first, last + 1))


def markdown_cell(value: object) -> str:
    return str(value).replace("|", r"\|").replace("\n", " ")


def pct(value: float | None) -> str:
    return "—" if value is None else f"{100 * value:.1f} %"
