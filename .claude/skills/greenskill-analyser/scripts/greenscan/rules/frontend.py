"""Front-end rules: GS601 (images), GS602 (heavy imports), GS603 (autoplay media), GS604 (DOM in loops),
GS605 (useEffect without deps), GS606 (web fonts), GS607 (high-frequency events), GS609 (trackers),
GS610 (CSS animations), GS611 (heavy assets), GS612 (blocking resources)."""
from __future__ import annotations

import re

from ..registry import FileContext, detector
from .common import JS

# ---------------------------------------------------------------------------------------------------------
# HTML helpers
# ---------------------------------------------------------------------------------------------------------
_TAG = re.compile(r"<(img|video|audio|iframe|script|link|source|picture|/picture)\b([^<>]*)>", re.I | re.S)


def _attr(attrs: str, name: str) -> str | None:
    m = re.search(r"(?:^|\s)" + re.escape(name) + r"\s*(?:=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+))?", attrs, re.I)
    if not m:
        return None
    v = m.group(1) or ""
    return v.strip("\"'")


def _head_end(src: str) -> int:
    m = re.search(r"</head\s*>|<body\b", src, re.I)
    return m.start() if m else -1


_TRACKERS = re.compile(
    r"googletagmanager\.com|google-analytics\.com|analytics\.google\.com|connect\.facebook\.net|"
    r"static\.hotjar\.com|script\.hotjar\.com|cdn\.segment\.(?:com|io)|cdn\.mxpnl\.com|mixpanel\.com/|"
    r"doubleclick\.net|googlesyndication\.com|clarity\.ms|snap\.licdn\.com|analytics\.tiktok\.com|"
    r"static\.ads-twitter\.com|cdn\.amplitude\.com|fullstory\.com/s/fs\.js|js\.hs-scripts\.com|"
    r"widget\.intercom\.io|cdn\.heapanalytics\.com|plausible\.io/js|matomo\.cloud|sc-static\.net|"
    r"bat\.bing\.com|quantserve\.com|scorecardresearch\.com|criteo\.(?:net|com)|taboola\.com|outbrain\.com",
    re.I)

_CSS_PACKS = re.compile(
    r"bootstrap(?:@[\w.]+)?/dist/css/bootstrap(?:\.min)?\.css|/bootstrap(?:\.min)?\.css|font-?awesome[^\"']*/(?:all|"
    r"fontawesome)(?:\.min)?\.css|/font-awesome(?:\.min)?\.css|bulma(?:\.min)?\.css|foundation(?:\.min)?\.css|"
    r"materialize(?:\.min)?\.css|semantic(?:\.min)?\.css|tailwind(?:\.min)?\.css|animate(?:\.min)?\.css|"
    r"uikit(?:\.min)?\.css|bootstrap-icons(?:\.min)?\.css", re.I)

_OLD_IMG = re.compile(r"\.(png|jpe?g|gif|bmp|tiff?)(?:[?#][^\"']*)?$", re.I)


@detector(("GS601", "GS603", "GS606", "GS609", "GS612"), ("html",), segments=("html",))
def html_rules(ctx: FileContext) -> None:
    src = ctx.masked
    head_end = _head_end(src)
    picture_depth = 0
    picture_modern = False
    for m in _TAG.finditer(src):
        tag = m.group(1).lower()
        attrs = m.group(2)
        off = m.start()
        if tag == "picture":
            picture_depth += 1
            close = src.lower().find("</picture", m.end())
            inner = src[m.end():close if close > 0 else m.end() + 2000]
            picture_modern = bool(re.search(r"image/(?:webp|avif)|\.(?:webp|avif)\b", inner, re.I))
            continue
        if tag == "/picture":
            picture_depth = max(0, picture_depth - 1)
            picture_modern = False
            continue
        if tag == "img":
            s = _attr(attrs, "src") or ""
            srcset = _attr(attrs, "srcset") or ""
            if s.startswith("data:") or not s:
                continue
            om = _OLD_IMG.search(s)
            if om and not (picture_depth and picture_modern) and not re.search(r"\.(?:webp|avif)\b", srcset, re.I):
                fmt = om.group(1).upper().replace("JPEG", "JPG")
                if fmt == "GIF":
                    ctx.report("GS603", off, conf="medium", op="GIF animé (préférer une vidéo ou un WebP animé)")
                else:
                    ctx.report("GS601", off, conf="high", op=f"format {fmt} sans alternative WebP/AVIF ({s[:60]})")
            continue
        if tag in ("video", "audio"):
            if _attr(attrs, "autoplay") is not None:
                ctx.report("GS603", off, conf="high", op=f"<{tag} autoplay>")
            elif (_attr(attrs, "preload") or "").lower() == "auto":
                ctx.report("GS603", off, conf="medium", op=f"<{tag} preload=\"auto\">")
            continue
        if tag == "iframe":
            s = _attr(attrs, "src") or ""
            if re.search(r"youtube\.com/embed|youtube-nocookie\.com|player\.vimeo\.com|dailymotion\.com/embed", s, re.I):
                if re.search(r"autoplay=1", s):
                    ctx.report("GS603", off, conf="high", op="vidéo embarquée en autoplay")
                elif (_attr(attrs, "loading") or "").lower() != "lazy":
                    ctx.report("GS603", off, conf="medium",
                               op="lecteur vidéo embarqué chargé d'office (façade / loading=\"lazy\")")
            continue
        if tag == "script":
            s = _attr(attrs, "src")
            if s and _TRACKERS.search(s):
                host = re.sub(r"^(?:https?:)?//", "", s).split("/")[0]
                ctx.report("GS609", off, conf="high", op=f"script tiers {host}")
                continue
            if s and 0 <= off < head_end and _attr(attrs, "defer") is None and _attr(attrs, "async") is None and \
                    (_attr(attrs, "type") or "").lower() != "module":
                ctx.report("GS612", off, conf="high", op=f"<script src> bloquant dans <head> ({s[:60]})")
            continue
        if tag == "link":
            rel = (_attr(attrs, "rel") or "").lower()
            href = _attr(attrs, "href") or ""
            if "stylesheet" in rel or "preload" in rel:
                if re.search(r"fonts\.googleapis\.com/css", href, re.I):
                    _google_fonts(ctx, off, href)
                    continue
                if "stylesheet" in rel and _CSS_PACKS.search(href):
                    name = re.sub(r"[?#].*$", "", href).rstrip("/").split("/")[-1]
                    ctx.report("GS612", off, conf="high", op=f"pack CSS complet {name}")
    # inline tracker snippets
    for m in re.finditer(r"<script\b[^>]*>", src, re.I):
        end = src.lower().find("</script", m.end())
        body = ctx.text[m.end():end if end > 0 else m.end()]
        if re.search(r"googletagmanager\.com/gtm\.js|fbq\s*\(\s*['\"]init|hotjar|_paq\.push|clarity\.ms", body):
            ctx.report("GS609", m.start(), conf="medium", op="snippet de suivi tiers en ligne")


def _google_fonts(ctx: FileContext, off: int, href: str) -> None:
    href = href.replace("&amp;", "&")
    families = re.findall(r"family=([^&:]+)(?::([^&]*))?", href)
    weights = 0
    for _, spec in families:
        if not spec:
            weights += 1
            continue
        vals = spec.split("@", 1)[-1]
        weights += max(1, len([v for v in re.split(r"[;,]", vals) if v.strip()]) // (2 if "ital" in spec else 1))
    if weights > 4 or len(families) > 2:
        ctx.report("GS606", off, conf="high", op=f"{len(families)} familles, ~{weights} graisses via Google Fonts")
    elif "display=" not in href:
        ctx.report("GS606", off, conf="low", op="Google Fonts sans display=swap")


# ---------------------------------------------------------------------------------------------------------
# CSS (files and <style> blocks)
# ---------------------------------------------------------------------------------------------------------
_LAYOUT_PROPS = re.compile(r"(?<![\w-])(top|left|right|bottom|width|height|min-width|max-width|min-height|max-height|"
                           r"margin(?:-\w+)?|padding(?:-\w+)?|font-size|line-height|border(?:-\w+)?-width|"
                           r"box-shadow|filter)\s*:", re.I)


@detector(("GS606", "GS610"), ("css", "scss", "less"))
def css_rules(ctx: FileContext) -> None:
    src = ctx.masked
    reduced = [(m.start(), _block_end(src, m.end())) for m in
               re.finditer(r"@media[^{]*prefers-reduced-motion\s*:\s*no-preference[^{]*\{", src, re.I)]
    for m in re.finditer(r"(?<![\w-])animation(?:-iteration-count)?\s*:([^;}]*)", src, re.I):
        if re.search(r"\binfinite\b", m.group(1), re.I) and not any(a <= m.start() < b for a, b in reduced):
            ctx.report("GS610", m.start(), conf="high", op="animation infinie (tourne en continu, même hors écran)")
    for m in re.finditer(r"@(?:-webkit-)?keyframes\s+[\w-]+\s*\{", src, re.I):
        end = _block_end(src, m.end())
        body = src[m.end():end]
        seen_lines: set[int] = set()
        for p in _LAYOUT_PROPS.finditer(body):
            off = m.end() + p.start()
            ln = ctx.line_of(off)
            if ln in seen_lines:
                continue
            seen_lines.add(ln)
            ctx.report("GS610", off, conf="high", op=f"keyframes animant « {p.group(1)} » (layout/paint à chaque frame)")
    for m in re.finditer(r"(?<![\w-])transition(?:-property)?\s*:([^;}]*)", src, re.I):
        props = _LAYOUT_PROPS.findall(m.group(1) + ":")
        if re.search(r"\b(?:top|left|width|height|margin|padding)\b", m.group(1)) and props:
            ctx.report("GS610", m.start(), conf="low", op="transition sur une propriété de layout")
    # web fonts
    for m in re.finditer(r"@import\s+(?:url\()?\s*[\"']?([^\"')]*fonts\.googleapis\.com/css[^\"')]*)", ctx.text, re.I):
        _google_fonts(ctx, m.start(), m.group(1))
    faces = list(re.finditer(r"@font-face\s*\{", src, re.I))
    for m in faces:
        body = ctx.text[m.end():_block_end(src, m.end())]
        if re.search(r"\.(?:ttf|otf|eot)\b", body, re.I) and not re.search(r"\.woff2\b", body, re.I):
            ctx.report("GS606", m.start(), conf="medium", op="@font-face en TTF/OTF sans WOFF2")
    if len(faces) > 6:
        ctx.report("GS606", faces[6].start(), conf="low", op=f"{len(faces)} déclarations @font-face")


def _block_end(src: str, start: int) -> int:
    depth = 1
    j = start
    while j < len(src) and depth:
        c = src[j]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        j += 1
    return j


# ---------------------------------------------------------------------------------------------------------
# GS611 - heavy assets on disk
# ---------------------------------------------------------------------------------------------------------
_ASSET_LIMITS = {  # extension group → (medium, high) thresholds in bytes
    "img": (300_000, 1_000_000), "font": (150_000, 400_000), "video": (5_000_000, 20_000_000),
    "audio": (3_000_000, 10_000_000),
}
_NON_SHIPPED_ASSET_DIRS = frozenset({
    "docs", "doc", "documentation",
    "reference", "references",
    "design", "mockups", "screenshots",
    "source", "src-assets", "raw",
})


def _is_non_shipped_asset(rel: str) -> bool:
    """True when the asset lives in a documentation, reference, design, or source-only folder."""
    parts = rel.replace("\\", "/").split("/")[:-1]
    return any(p.lower() in _NON_SHIPPED_ASSET_DIRS for p in parts if p)


@detector("GS611", ("asset",), segments=("asset",))
def gs611(ctx: FileContext) -> None:
    if _is_non_shipped_asset(ctx.rel):
        return
    ext = ctx.rel.rsplit(".", 1)[-1].lower()
    group = ("img" if ext in ("png", "jpg", "jpeg", "gif", "bmp", "tif", "tiff", "webp", "avif") else
             "font" if ext in ("ttf", "otf", "woff", "woff2", "eot") else
             "video" if ext in ("mp4", "webm", "mov") else "audio")
    med, high = _ASSET_LIMITS[group]
    size = ctx.size or 0
    if group == "font" and ext in ("ttf", "otf", "eot") and size > 50_000:
        ctx.report("GS611", line=1, conf="medium", op=f"police {ext.upper()} de {size // 1024} Ko (woff2 sous-ensemblé)")
        return
    if group == "img" and ext in ("bmp", "tif", "tiff") and size > 50_000:
        ctx.report("GS611", line=1, conf="high", op=f"image {ext.upper()} non compressée ({size // 1024} Ko)")
        return
    if size >= high:
        ctx.report("GS611", line=1, conf="high", op=f"{ext.upper()} de {size / 1e6:.1f} Mo")
    elif size >= med:
        ctx.report("GS611", line=1, conf="medium", op=f"{ext.upper()} de {size // 1024} Ko")


# ---------------------------------------------------------------------------------------------------------
# GS602 - whole heavy dependency imported
# ---------------------------------------------------------------------------------------------------------
_HEAVY = {  # module → (confidence, label)
    "moment": ("high", "moment (~300 Ko avec les locales)"),
    "moment-timezone": ("high", "moment-timezone"),
    "lodash": ("high", "lodash complet (~70 Ko)"),
    "underscore": ("medium", "underscore complet"),
    "jquery": ("medium", "jQuery"),
    "rxjs": ("low", "rxjs"),
    "core-js": ("medium", "core-js complet"),
    "@babel/polyfill": ("medium", "@babel/polyfill"),
    "aws-sdk": ("high", "aws-sdk v2 complet"),
    "antd": ("medium", "antd"),
    "chart.js/auto": ("low", "chart.js/auto (tous les graphiques)"),
    "three": ("low", "three.js complet"),
    "@mui/icons-material": ("high", "toutes les icônes MUI"),
    "@fortawesome/free-solid-svg-icons": ("medium", "toutes les icônes Font Awesome"),
    "bootstrap": ("medium", "bootstrap JS complet"),
}


@detector("GS602", JS)
def gs602(ctx: FileContext) -> None:
    text = ctx.text
    for m in re.finditer(r"^[ \t]*(?:import\s+(?:([\w$]+)\s*,?\s*)?(\*\s+as\s+[\w$]+|\{[^}]*\})?\s*(?:from\s+)?|"
                         r"(?:const|let|var)\s+([\w$]+|\{[^}]*\})\s*=\s*require\s*\(\s*)([\"'])([^\"']+)\4",
                         text, re.M):
        mod = m.group(5)
        default, ns, req = m.group(1), m.group(2), m.group(3)
        if mod not in _HEAVY:
            continue
        conf, label = _HEAVY[mod]
        if mod == "lodash" and ns and ns.startswith("{"):
            conf = "medium"  # CommonJS lodash: named imports are still not tree-shaken
        if mod in ("@mui/icons-material", "@fortawesome/free-solid-svg-icons") and not (ns or "").startswith("*"):
            continue  # named imports are tree-shaken
        if mod in ("rxjs", "three", "antd", "bootstrap") and (ns or "").startswith("{"):
            continue
        if not (default or ns or req) and mod not in ("core-js", "@babel/polyfill"):
            continue
        ctx.report("GS602", m.start(), conf=conf, op=label)


# ---------------------------------------------------------------------------------------------------------
# GS604 - DOM queries / layout reads interleaved with writes inside loops
# ---------------------------------------------------------------------------------------------------------
_DOM_QUERY = re.compile(r"\bdocument\s*\.\s*(querySelector(?:All)?|getElementById|getElementsBy\w+)\s*\(")
_LAYOUT_READ = re.compile(r"\.\s*(getBoundingClientRect|getClientRects)\s*\(|\.\s*(offset(?:Width|Height|Top|Left)|"
                          r"client(?:Width|Height|Top|Left)|scroll(?:Width|Height|Top|Left))\b(?!\s*=[^=])|"
                          r"\bgetComputedStyle\s*\(|\binnerText\b(?!\s*=[^=])")
_DOM_WRITE = re.compile(r"\.\s*(?:append|appendChild|prepend|insertBefore|replaceChildren|replaceWith|before|after|"
                        r"insertAdjacentHTML|insertAdjacentElement|remove|removeChild|setAttribute)\s*\(|"
                        r"\.\s*(?:innerHTML|outerHTML|className)\s*\+?=(?!=)|\.\s*style\s*\.\s*\w+\s*=(?!=)|"
                        r"\.\s*classList\s*\.\s*(?:add|remove|toggle)\s*\(")


@detector("GS604", JS)
def gs604(ctx: FileContext) -> None:
    src = ctx.masked
    if not re.search(r"\bdocument\b|\bwindow\b|HTMLElement|getBoundingClientRect|\.style\b", src):
        return
    for m in _DOM_QUERY.finditer(src):
        loops = ctx.loops(m.start())
        if not loops:
            continue
        args = ctx.call_args(m.end() - 1)
        lit = ctx.literal_at(m.end())
        if lit is None or args.strip() != src[lit.start:lit.end]:
            continue  # selector computed from the item → not hoistable
        ctx.report("GS604", m.start(), conf="high", op=f"document.{m.group(1)}() identique à chaque itération")
    done: set[int] = set()
    for m in _LAYOUT_READ.finditer(src):
        loops = ctx.loops(m.start())
        if not loops:
            continue
        lp = loops[0]
        before = src[lp.start:m.start()]
        if not _DOM_WRITE.search(before):
            # also a write later in the same body interleaves with the next iteration's read
            after = src[m.end():lp.end]
            if not _DOM_WRITE.search(after):
                continue
        ln = ctx.line_of(m.start())
        if ln in done:
            continue
        done.add(ln)
        what = (m.group(1) or m.group(2) or "getComputedStyle").strip()
        ctx.report("GS604", m.start(), conf="high",
                   op=f"lecture de layout ({what}) après une écriture DOM : reflow forcé à chaque itération")
    for m in re.finditer(r"\.\s*innerHTML\s*\+=", src):
        if ctx.loops(m.start()):
            ctx.report("GS604", m.start(), conf="high", op="innerHTML += (re-parse du conteneur à chaque itération)")


# ---------------------------------------------------------------------------------------------------------
# GS605 - useEffect without dependency array
# ---------------------------------------------------------------------------------------------------------
@detector("GS605", JS)
def gs605(ctx: FileContext) -> None:
    src = ctx.masked
    if "useEffect" not in src and "useLayoutEffect" not in src:
        return
    for m in re.finditer(r"\b(?:React\.)?(useEffect|useLayoutEffect)\s*\(", src):
        args = ctx.call_args(m.end() - 1)
        depth = 0
        top_commas = 0
        for c in args:
            if c in "([{":
                depth += 1
            elif c in ")]}":
                depth -= 1
            elif c == "," and depth == 0:
                top_commas += 1
        if top_commas >= 1:
            continue  # a dependency array (or explicit undefined) is given
        does = []
        if re.search(r"\bfetch\s*\(|\baxios\b|\.get\s*\(|\.post\s*\(", args):
            does.append("lance une requête")
        if re.search(r"\bset[A-Z]\w*\s*\(|\.then\s*\(\s*set[A-Z]", args):
            does.append("modifie l'état")
        if re.search(r"addEventListener|setInterval|subscribe\s*\(|new\s+WebSocket", args):
            does.append("s'abonne")
        conf = "high" if does else "medium"
        ctx.report("GS605", m.start(), conf=conf, op=" et ".join(does) or "s'exécute")


# ---------------------------------------------------------------------------------------------------------
# GS607 - high-frequency events without debounce / throttle
# ---------------------------------------------------------------------------------------------------------
_HF_EVENTS = r"input|scroll|resize|mousemove|pointermove|touchmove|wheel|keyup|keydown|keypress|drag|dragover|" \
             r"deviceorientation|devicemotion|selectionchange"
_REGULATED = re.compile(r"\b(?:debounce|throttle|setTimeout|clearTimeout|requestAnimationFrame|requestIdleCallback|"
                        r"useDeferredValue|startTransition|IntersectionObserver)\b|\bdebounced?\w*|\bthrottled?\w*", re.I)
_HEAVY_HANDLER = re.compile(r"\bfetch\s*\(|\baxios\b|XMLHttpRequest|querySelectorAll|innerHTML|\.filter\s*\(|"
                            r"\.sort\s*\(|getBoundingClientRect|localStorage|\.render\s*\(")


@detector("GS607", JS)
def gs607(ctx: FileContext) -> None:
    src = ctx.masked
    for m in re.finditer(r"\.\s*addEventListener\s*\(\s*([\"'`])", src):
        lit = ctx.literal_at(m.end() - 1)
        if lit is None or not re.fullmatch(_HF_EVENTS, lit.value):
            continue
        args = ctx.call_args(src.find("(", m.start()))
        parts = args.split(",", 2)
        if len(parts) < 2:
            continue
        handler = parts[1].strip()
        options = parts[2] if len(parts) > 2 else ""
        if _REGULATED.search(handler):
            continue
        body = handler
        raw_body = handler
        hm = re.fullmatch(r"(?:this\.)?([\w$]+)", handler)
        if hm:
            name = hm.group(1)
            dm = re.search(r"(?:function\s+" + re.escape(name) + r"\s*\(|(?:const|let|var)\s+" + re.escape(name) +
                           r"\s*=\s*)", src)
            if dm is None:
                continue  # handler defined elsewhere: unknown
            init = src[dm.end():dm.end() + 120]
            if _REGULATED.search(init.split("\n")[0]):
                continue  # const onInput = debounce(...)
            brace = src.find("{", dm.end())
            body = src[brace:_block_end(src, brace + 1)] if brace >= 0 else ""
            raw_body = ctx.text[brace:_block_end(src, brace + 1)] if brace >= 0 else ""
            if _REGULATED.search(raw_body):
                continue
        heavy = bool(_HEAVY_HANDLER.search(body))
        if not heavy:
            if lit.value in ("scroll", "touchmove", "wheel") and re.search(r"passive\s*:\s*true", options):
                continue
            if lit.value in ("keydown", "keyup") and re.fullmatch(
                r"""\{\s*if\s*\(\s*[\w$]+\.key\s*={2,3}\s*(['"])Escape\1\s*\)\s*\{[^{}]*\}\s*\}?""",
                raw_body.strip()
            ):
                continue
        conf = "high" if heavy else "medium"
        ctx.report("GS607", m.start(), conf=conf, op=lit.value)
