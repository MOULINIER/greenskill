#!/usr/bin/env python3
"""Package the greenskill-analyser skill for distribution (stdlib only).

Outputs (in dist/):
  greenskill-analyser.zip   upload to claude.ai (Settings > Capabilities > Skills) or the Skills API.
                            The zip root is the skill folder; Claude Code-only frontmatter keys
                            (hooks, argument-hint, ...) are stripped because the upload validator only
                            accepts name, description, license, allowed-tools, metadata, compatibility.
  greenskill-plugin/        (--plugin) slim Claude Code plugin: manifest + skill + hooks only,
                            without the datasets/evals of this repository.

Usage (Python 3.10+, replace python3 with py -3 on Windows PowerShell):
  python3 tools/package_skill.py            # build the zip
  python3 tools/package_skill.py --plugin   # also build dist/greenskill-plugin/
  python3 tools/package_skill.py --check    # validate only
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_NAME = "greenskill-analyser"
SKILL_DIR = ROOT / ".claude" / "skills" / SKILL_NAME
DIST = ROOT / "dist"

EXCLUDE_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache", "node_modules", ".greenskill", "evals"}
EXCLUDE_GLOBS = ("*.pyc", "*.pyo", ".DS_Store", "Thumbs.db", "*.log", "*.tmp", ".greenbench-snapshot.json")
UPLOAD_KEYS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
MAX_ZIP_BYTES = 8 * 1024 * 1024  # conservative: keep the skill tiny (it is loaded on demand)


def included_files(skill_dir: Path) -> list[Path]:
    files = []
    for path in sorted(skill_dir.rglob("*")):
        rel = path.relative_to(skill_dir)
        if not path.is_file() or any(part in EXCLUDE_DIRS for part in rel.parts):
            continue
        if any(fnmatch.fnmatch(path.name, pattern) for pattern in EXCLUDE_GLOBS):
            continue
        files.append(path)
    return files


def split_frontmatter(text: str) -> tuple[list[str], str]:
    text = text.replace("\r\n", "\n")
    match = re.match(r"^---\n(.*?)\n---\n?", text, re.DOTALL)
    if not match:
        raise ValueError("SKILL.md: frontmatter YAML manquant (doit commencer par ---)")
    return match.group(1).split("\n"), text[match.end():]


def top_level_blocks(lines: list[str]) -> dict[str, list[str]]:
    """Group frontmatter lines by top-level key (indented/continuation lines follow their key)."""
    blocks: dict[str, list[str]] = {}
    key = None
    for line in lines:
        m = re.match(r"^([A-Za-z0-9_-]+):", line)
        if m and not line.startswith((" ", "\t")):
            key = m.group(1)
            blocks[key] = [line]
        elif key is not None:
            blocks[key].append(line)
    return blocks


def scalar(block: list[str]) -> str:
    value = block[0].split(":", 1)[1].strip()
    if value in {">", ">-", "|", "|-"}:
        value = " ".join(line.strip() for line in block[1:])
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return value


def validate(skill_dir: Path) -> tuple[list[str], dict[str, list[str]], str]:
    errors: list[str] = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [f"{skill_md} introuvable"], {}, ""
    lines, body = split_frontmatter(skill_md.read_text(encoding="utf-8"))
    blocks = top_level_blocks(lines)
    name = scalar(blocks.get("name", ["name:"]))
    desc = scalar(blocks.get("description", ["description:"]))
    if name != skill_dir.name:
        errors.append(f"name '{name}' doit être égal au nom du dossier '{skill_dir.name}'")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        errors.append("name : minuscules, chiffres et tirets, 64 caractères max")
    if re.search(r"anthropic|claude", name):
        errors.append("name : les mots réservés 'anthropic' et 'claude' sont interdits")
    if not desc or len(desc) > 1024:
        errors.append(f"description : 1 à 1024 caractères (actuel : {len(desc)})")
    if "<" in desc or ">" in desc:
        errors.append("description : chevrons < > interdits")
    nested = [p for p in skill_dir.rglob("SKILL.md") if p != skill_md
              and not any(part in EXCLUDE_DIRS for part in p.relative_to(skill_dir).parts)]
    if nested:
        errors.append(f"un seul SKILL.md autorisé, trouvé aussi : {nested}")
    body_lines = body.count("\n")
    if body_lines > 500:
        errors.append(f"corps de SKILL.md trop long ({body_lines} lignes > 500)")
    return errors, blocks, body


def upload_skill_md(blocks: dict[str, list[str]], body: str) -> str:
    kept = [line for key, block in blocks.items() if key in UPLOAD_KEYS for line in block]
    return "---\n" + "\n".join(kept) + "\n---\n" + body


def build_zip(skill_dir: Path, blocks: dict[str, list[str]], body: str) -> Path:
    DIST.mkdir(exist_ok=True)
    target = DIST / f"{SKILL_NAME}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in included_files(skill_dir):
            arcname = f"{SKILL_NAME}/{path.relative_to(skill_dir).as_posix()}"
            if path.name == "SKILL.md" and path.parent == skill_dir:
                zf.writestr(arcname, upload_skill_md(blocks, body))
            else:
                zf.write(path, arcname)
    return target


def build_plugin(skill_dir: Path) -> Path:
    out = DIST / "greenskill-plugin"
    if out.exists():
        shutil.rmtree(out)
    for path in included_files(skill_dir):
        dest = out / "skills" / SKILL_NAME / path.relative_to(skill_dir)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)
    manifest = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    manifest.pop("skills", None)  # default skills/ and hooks/hooks.json locations
    (out / ".claude-plugin").mkdir(parents=True)
    (out / ".claude-plugin" / "plugin.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    hooks_text = (ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8")
    hooks_text = hooks_text.replace("/.claude/skills/", "/skills/")
    (out / "hooks").mkdir()
    (out / "hooks" / "hooks.json").write_text(hooks_text, encoding="utf-8")
    return out


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true", help="validate only, build nothing")
    parser.add_argument("--plugin", action="store_true", help="also build dist/greenskill-plugin/")
    args = parser.parse_args()

    errors, blocks, body = validate(SKILL_DIR)
    if errors:
        for error in errors:
            print(f"ERREUR : {error}", file=sys.stderr)
        return 1
    stripped = sorted(set(blocks) - UPLOAD_KEYS)
    files = included_files(SKILL_DIR)
    print(f"OK : {SKILL_NAME} valide ({len(files)} fichiers, "
          f"{sum(p.stat().st_size for p in files) / 1024:.0f} Ko non compressés)")
    if args.check:
        return 0
    target = build_zip(SKILL_DIR, blocks, body)
    size = target.stat().st_size
    print(f"zip : {target.relative_to(ROOT)} ({size / 1024:.0f} Ko)"
          + (f" - clés Claude Code retirées pour l'upload : {', '.join(stripped)}" if stripped else ""))
    if size > MAX_ZIP_BYTES:
        print(f"ATTENTION : zip > {MAX_ZIP_BYTES // (1024 * 1024)} Mo", file=sys.stderr)
    if args.plugin:
        print(f"plugin : {build_plugin(SKILL_DIR).relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
