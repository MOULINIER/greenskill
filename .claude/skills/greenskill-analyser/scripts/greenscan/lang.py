"""File discovery, language detection and embedded-block extraction (contracts §6).

Embedded blocks (``<script>`` / ``<style>`` in .html/.vue/.svelte/.astro, the Astro front-matter) are
returned as *full-length* texts where everything outside the block is blanked with spaces (newlines
kept). Offsets and line numbers therefore stay identical to the original file - no remapping needed.
"""
from __future__ import annotations

import fnmatch
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_SKIP_DIRS = frozenset({
    "node_modules", "bin", "obj", ".git", "dist", "build", "vendor", "venv", ".venv", "env", "__pycache__",
    ".tox", ".mypy_cache", ".pytest_cache", ".idea", ".vs", ".vscode", "target", "coverage", ".next",
    ".nuxt", ".svelte-kit", ".cache", "out", ".gradle", "site-packages", "bower_components", ".terraform",
    "CMakeFiles", "_deps",
})

EXT_LANG: dict[str, str] = {
    ".py": "python", ".pyw": "python",
    ".js": "javascript", ".mjs": "javascript", ".cjs": "javascript", ".jsx": "javascript",
    ".ts": "typescript", ".mts": "typescript", ".cts": "typescript", ".tsx": "typescript",
    ".java": "java", ".cs": "csharp", ".go": "go", ".rs": "rust", ".php": "php",
    ".c": "c", ".h": "c",
    ".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp", ".c++": "cpp",
    ".hpp": "cpp", ".hh": "cpp", ".hxx": "cpp", ".h++": "cpp",
    ".ipp": "cpp", ".inl": "cpp", ".tpp": "cpp",
    ".sql": "sql", ".html": "html", ".htm": "html",
    ".css": "css", ".scss": "css", ".sass": "css", ".less": "css",
    ".vue": "html", ".svelte": "html", ".astro": "html",
    ".cshtml": "csharp", ".razor": "csharp", ".twig": "php",
}
#: Template languages handled "light" (loops of the template + HTML rules).
TEMPLATE_EXTS = (".cshtml", ".razor", ".blade.php", ".twig")
COMPONENT_EXTS = (".vue", ".svelte", ".astro")
ASSET_EXTS = frozenset({".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".webp", ".avif",
                        ".ttf", ".otf", ".woff", ".woff2", ".eot", ".mp4", ".webm", ".mov", ".mp3", ".wav"})
CONFIG_NAMES = re.compile(r"^(\.env(\..+)?|appsettings(\.[\w-]+)?\.json|application(-[\w-]+)?\.(properties|ya?ml)|"
                          r"package\.json|docker-compose[\w.-]*\.ya?ml|compose\.ya?ml)$", re.I)

MAX_TEXT_BYTES = 1_500_000
MAX_LINE_LEN = 1000          # a line longer than this in a code file means minified/generated
MINIFIED_NAME = re.compile(r"[.-]min\.(js|css)$|\.bundle\.js$|\.map$", re.I)
_CPP_HEADER = re.compile(r"\b(?:namespace|class)\s+\w+|\btemplate\s*<|(?<!:)::(?!:)")
_HEADER_SAMPLE_BYTES = 65536


def _header_language(path: Path) -> str:
    # Most headers expose their declarations near the top. Ignore markers in comments and literals.
    from .lexer import mask

    try:
        with path.open("rb") as stream:
            sample = stream.read(_HEADER_SAMPLE_BYTES)
    except OSError:
        return "c"
    text = sample.decode("utf-8-sig", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
    return "cpp" if _CPP_HEADER.search(mask(text, "cpp")[0]) else "c"


@dataclass
class SourceFile:
    """A file selected for scanning."""

    path: Path
    rel: str                      # relative POSIX path (relative to scan root)
    language: str                 # contract language code, or "asset" / "config"
    kind: str = "code"            # code | template | component | asset | config
    size: int = 0
    text: str = ""
    lines: list[str] = field(default_factory=list)


def detect_language(path: Path) -> tuple[str | None, str]:
    """Return ``(language, kind)`` for ``path`` (``(None, "")`` if not handled)."""
    name = path.name
    low = name.lower()
    if low == "dockerfile" or low.startswith("dockerfile.") or low.endswith(".dockerfile") or low == "containerfile":
        return "dockerfile", "code"
    if CONFIG_NAMES.match(name):
        return "config", "config"
    if low.endswith(".blade.php"):
        return "php", "template"
    ext = os.path.splitext(low)[1]
    if ext in ASSET_EXTS:
        return "asset", "asset"
    lang = _header_language(path) if ext == ".h" else EXT_LANG.get(ext)
    if not lang:
        return None, ""
    if ext in (".cshtml", ".razor", ".twig"):
        return lang, "template"
    if ext in COMPONENT_EXTS:
        return lang, "component"
    return lang, "code"


def _match_any(rel: str, patterns: list[str]) -> bool:
    if not patterns:
        return False
    parts = rel.split("/")
    for pat in patterns:
        pat = pat.replace("\\", "/").rstrip("/")
        if fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch(rel, pat + "/*") or fnmatch.fnmatch(rel, "*/" + pat):
            return True
        if any(fnmatch.fnmatch(part, pat) for part in parts):
            return True
    return False


def discover(paths: list[str], exclude: list[str] | None = None,
             only_files: set[str] | None = None) -> tuple[Path, list[SourceFile]]:
    """Walk ``paths`` and return ``(root, files)``.

    ``root`` is the common directory (rel paths in findings are relative to it). Default noisy directories
    (node_modules, bin, obj, .git, dist, build, vendor, venv…) are skipped when walking, but a path given
    explicitly is always scanned. ``only_files`` (absolute, normalised) restricts to a set (``--changed``).
    """
    exclude = exclude or []
    abs_paths = [Path(p).resolve() for p in paths]
    if len(abs_paths) == 1:
        root = abs_paths[0] if abs_paths[0].is_dir() else abs_paths[0].parent
    else:
        try:
            root = Path(os.path.commonpath([str(p if p.is_dir() else p.parent) for p in abs_paths]))
        except ValueError:  # different drives on Windows
            root = Path.cwd()
    seen: set[str] = set()
    out: list[SourceFile] = []

    def add(fp: Path) -> None:
        key = os.path.normcase(str(fp))
        if key in seen:
            return
        seen.add(key)
        if only_files is not None and key not in only_files:
            return
        lang, kind = detect_language(fp)
        if not lang:
            return
        try:
            rel = fp.relative_to(root).as_posix()
        except ValueError:
            rel = fp.as_posix()
        if _match_any(rel, exclude):
            return
        if kind != "asset" and MINIFIED_NAME.search(fp.name):
            return
        try:
            size = fp.stat().st_size
        except OSError:
            return
        out.append(SourceFile(path=fp, rel=rel, language=lang, kind=kind, size=size))

    for p in abs_paths:
        if p.is_file():
            add(p)
            continue
        for dirpath, dirnames, filenames in os.walk(p):
            dirnames[:] = sorted(d for d in dirnames
                                 if d not in DEFAULT_SKIP_DIRS and not d.startswith("cmake-build-")
                                 and (not d.startswith(".") or d == ".github"))
            if exclude:
                base = Path(dirpath)
                kept = []
                for d in dirnames:
                    try:
                        drel = (base / d).relative_to(root).as_posix()
                    except ValueError:
                        drel = d
                    if not _match_any(drel, exclude):
                        kept.append(d)
                dirnames[:] = kept
            for fn in sorted(filenames):
                add(Path(dirpath) / fn)
    return root, out


def load_text(sf: SourceFile) -> bool:
    """Read the file text (UTF-8, ``errors="replace"``, CRLF normalised).

    Returns ``False`` for binary, oversized or minified files (which are then skipped).
    """
    if sf.size > MAX_TEXT_BYTES:
        return False
    try:
        raw = sf.path.read_bytes()
    except OSError:
        return False
    if b"\x00" in raw[:8192]:
        return False
    text = raw.decode("utf-8", errors="replace")
    if text.startswith("﻿"):
        text = text[1:]
    if "\r" in text:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    if sf.kind not in ("config",) and sf.language not in ("sql",):
        long_lines = sum(1 for ln in lines if len(ln) > MAX_LINE_LEN)
        if long_lines and (long_lines > 3 or long_lines * 20 > len(lines)):
            return False
    sf.text = text
    sf.lines = lines
    return True


# ---------------------------------------------------------------------------------------------------------
# Embedded blocks
# ---------------------------------------------------------------------------------------------------------
_SCRIPT_RE = re.compile(r"<script\b([^>]*)>(.*?)</script\s*>", re.I | re.S)
_STYLE_RE = re.compile(r"<style\b([^>]*)>(.*?)</style\s*>", re.I | re.S)
_TYPE_ATTR = re.compile(r"""\btype\s*=\s*["']?([\w/+.-]+)""", re.I)
_LANG_ATTR = re.compile(r"""\blang\s*=\s*["']?(\w+)""", re.I)
_BLANK = re.compile(r"[^\n]")


def blank(text: str) -> str:
    """Replace every character except newlines by a space (keeps offsets and line numbers)."""
    return _BLANK.sub(" ", text)


def extract_blocks(text: str, filename: str) -> list[tuple[str, str]]:
    """Return ``[(language, full_length_text)]`` for script/style blocks embedded in markup.

    Each returned text has the same length as ``text`` with non-block regions blanked.
    """
    spans: dict[str, list[tuple[int, int]]] = {}
    for m in _SCRIPT_RE.finditer(text):
        attrs, body = m.group(1), m.group(2)
        if not body.strip():
            continue
        t = _TYPE_ATTR.search(attrs)
        typ = t.group(1).lower() if t else ""
        if typ and not any(k in typ for k in ("javascript", "module", "babel", "jsx", "typescript", "ts")):
            continue
        lang_m = _LANG_ATTR.search(attrs)
        lang = "typescript" if (lang_m and lang_m.group(1).lower() in ("ts", "tsx", "typescript")) or "typescript" in typ \
            else "javascript"
        spans.setdefault(lang, []).append((m.start(2), m.end(2)))
    for m in _STYLE_RE.finditer(text):
        if m.group(2).strip():
            spans.setdefault("css", []).append((m.start(2), m.end(2)))
    if filename.lower().endswith(".astro") and text.startswith("---"):
        end = text.find("\n---", 3)
        if end > 0:
            spans.setdefault("typescript", []).append((3, end))
    out: list[tuple[str, str]] = []
    for lang, ranges in spans.items():
        pieces: list[str] = []
        pos = 0
        for s, e in sorted(ranges):
            pieces.append(blank(text[pos:s]))
            pieces.append(text[s:e])
            pos = e
        pieces.append(blank(text[pos:]))
        out.append((lang, "".join(pieces)))
    return out


def php_islands(text: str) -> list[tuple[int, int]]:
    """Spans of code inside ``<?php … ?>`` / ``<?= … ?>`` islands (end exclusive)."""
    spans: list[tuple[int, int]] = []
    pos = 0
    n = len(text)
    while pos < n:
        i = text.find("<?", pos)
        if i < 0:
            break
        j = i + 2
        if text.startswith("php", j):
            j += 3
        elif text.startswith("=", j):
            j += 1
        k = text.find("?>", j)
        if k < 0:
            spans.append((j, n))
            break
        spans.append((j, k))
        pos = k + 2
    return spans


def blank_php_html(text: str) -> str:
    """For PHP files, blank everything outside ``<?php … ?>`` islands (a ``;`` closes each island)."""
    if "<?" not in text:
        return text
    out: list[str] = []
    pos = 0
    for s, e in php_islands(text):
        out.append(blank(text[pos:s]))
        out.append(text[s:e])
        if e < len(text):
            out.append(";")
            pos = e + 1
        else:
            pos = e
    out.append(blank(text[pos:]))
    return "".join(out)


def php_html_part(text: str) -> str:
    """Inverse of :func:`blank_php_html` - keep only the HTML outside PHP islands."""
    if "<?" not in text:
        return ""
    out: list[str] = []
    pos = 0
    for s, e in php_islands(text):
        out.append(text[pos:max(pos, s - 5)])
        out.append(blank(text[max(pos, s - 5):min(len(text), e + 2)]))
        pos = min(len(text), e + 2)
    out.append(text[pos:])
    res = "".join(out)
    return res if len(res) == len(text) else blank(text)
