#!/usr/bin/env python3
"""Compte les lignes physiques des fichiers source suivis par Git."""

import argparse
from collections import Counter
from fnmatch import fnmatchcase
import json
from pathlib import Path, PurePosixPath
import subprocess


LANGUAGES = {
    ".c": "C", ".h": "C/C++", ".cc": "C++", ".cpp": "C++", ".hpp": "C++",
    ".cs": "C#", ".cshtml": "Razor", ".razor": "Razor", ".xaml": "XAML",
    ".css": "CSS", ".scss": "SCSS", ".sass": "Sass", ".less": "Less",
    ".dart": "Dart", ".go": "Go", ".html": "HTML", ".htm": "HTML", ".java": "Java",
    ".jsp": "JSP", ".js": "JavaScript", ".jsx": "JavaScript",
    ".mjs": "JavaScript", ".cjs": "JavaScript", ".ts": "TypeScript",
    ".tsx": "TypeScript", ".mts": "TypeScript", ".cts": "TypeScript",
    ".kt": "Kotlin", ".lua": "Lua", ".php": "PHP", ".phtml": "PHP",
    ".py": "Python", ".rb": "Ruby", ".rs": "Rust", ".sh": "Shell",
    ".sql": "SQL", ".svelte": "Svelte", ".twig": "Twig", ".vue": "Vue",
}

EXCLUDED_DIRS = {
    ".git", ".next", ".nuxt", ".svelte-kit", ".venv", "__pycache__", "bin",
    "bower_components", "build", "coverage", "dist", "generated", "node_modules",
    "obj", "site-packages", "target", "third-party", "third_party", "vendor",
    "vendored", "venv",
}
EXCLUDED_FILES = (
    "*.lock", "*-lock.*", "*.min.*", "*.bundle.*", "*.generated.*", "*.g.cs",
    "*.designer.cs", "*.map", "mavenwrapperdownloader.java",
)


def source_language(path, exclude=()):
    source = PurePosixPath(path.lower())
    if EXCLUDED_DIRS.intersection(source.parts[:-1]):
        return None
    if any(fnmatchcase(source.name, pattern) for pattern in EXCLUDED_FILES):
        return None
    if any(fnmatchcase(path, pattern) for pattern in exclude):
        return None
    if source.name.endswith(".blade.php"):
        return "Blade"
    return LANGUAGES.get(source.suffix)


def physical_lines(content):
    if b"\x00" in content:
        return 0
    # Traite CRLF, LF et CR et compte aussi une dernière ligne sans terminaison.
    return len(content.replace(b"\r\n", b"\n").replace(b"\r", b"\n").splitlines())


def count_loc(repo, exclude=()):
    repo = repo.resolve()
    root = subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "--show-toplevel"], encoding="utf-8"
    ).strip()
    if Path(root).resolve() != repo:
        raise ValueError(f"{repo} n'est pas la racine du dépôt Git")
    subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--verify", "HEAD"],
        check=True, stdout=subprocess.DEVNULL,
    )
    entries = subprocess.check_output(
        ["git", "-C", str(repo), "ls-files", "--stage", "-z"]
    )
    counts = Counter()
    for entry in entries.split(b"\x00"):
        if not entry:
            continue
        metadata, raw_path = entry.split(b"\t", 1)
        mode, _, stage = metadata.split()
        if mode not in {b"100644", b"100755"} or stage != b"0":
            continue
        path = raw_path.decode("utf-8", errors="surrogateescape")
        language = source_language(path, exclude)
        if language:
            counts[language] += physical_lines((repo / path).read_bytes())
    return {language: lines for language, lines in sorted(counts.items()) if lines}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, help="Racine du dépôt Git")
    parser.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                        help="Motif supplémentaire sur le chemin relatif (répétable)")
    args = parser.parse_args()
    print(json.dumps(count_loc(args.repo.resolve(), args.exclude), ensure_ascii=False))


if __name__ == "__main__":
    main()
