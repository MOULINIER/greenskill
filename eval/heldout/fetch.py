#!/usr/bin/env python3
"""Recrée les clones superficiels aux révisions du manifeste."""

import os
from pathlib import Path
import re
import subprocess
import sys
import tomllib


ROOT = Path(__file__).resolve().parent
REPO_URL = re.compile(r"https://github\.com/([\w-]+)/([\w.-]+)", re.ASCII)
GIT_ENV = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"}


def git(*args):
    return subprocess.check_output(["git", *args], env=GIT_ENV, text=True).strip()


def fetch_repo(entry, root):
    url, commit = entry["url"], entry["commit"]
    match = REPO_URL.fullmatch(url)
    if not match or not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError(f"URL ou SHA invalide dans le manifeste ({url})")
    target = root / "__".join(match.groups())

    if target.exists() or target.is_symlink():
        if target.is_symlink() or not (target / ".git").is_dir():
            raise ValueError(f"Le dossier existe déjà ({target})")
        existing_head = git("-C", str(target), "rev-parse", "HEAD")
        origin = git("-C", str(target), "remote", "get-url", "origin")
        if existing_head != commit or origin.removesuffix(".git") != url:
            raise ValueError(f"La révision ou l’origine diffère du manifeste ({target})")
        print(f"{target.name} {commit} · déjà présent", flush=True)
        return

    git("clone", "--depth", "1", "--no-checkout", "--", url, str(target))
    if git("-C", str(target), "rev-parse", "HEAD") != commit:
        git("-C", str(target), "fetch", "--depth", "1", "origin", commit)
    git("-C", str(target), "checkout", "--detach", commit)
    if git("-C", str(target), "rev-parse", "HEAD") != commit:
        raise ValueError(f"Révision inattendue ({target})")
    print(f"{target.name} {commit}", flush=True)


def main():
    with (ROOT / "manifest.toml").open("rb") as file:
        manifest = tomllib.load(file)
    root = ROOT / "repos"
    root.mkdir(exist_ok=True)
    failures = 0
    for entry in manifest["repos"]:
        try:
            fetch_repo(entry, root)
        except (ValueError, subprocess.CalledProcessError) as error:
            failures += 1
            print(f"{entry['url']} · {error}", file=sys.stderr)
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
