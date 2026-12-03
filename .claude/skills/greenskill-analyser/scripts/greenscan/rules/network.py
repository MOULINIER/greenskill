"""Network rules: GS401 (HTTP in loop), GS402 (sequential awaits), GS403 (no cache), GS404 (client per call),
GS405 (polling), GS407 (compression / cache headers), GS408 (chatty telemetry)."""
from __future__ import annotations

import re

from ..lexer import Region
from ..registry import FileContext, detector
from .common import (ALL_CODE, C_FAMILY, HTTP_CALL, JS, LLM_HINT, args_with_holes, depends_on, local_calls,
                     loop_names, native_declaration, rx, summaries)

_TELEMETRY = re.compile(r"(?i)sample|reading|measure|telemetr|sensor|metric|point|event|mesure|capteur|tick|frame|"
                        r"position|gps|beat")
_BATCH_ARG = re.compile(r"\[\s*\$?[\w.]+\s*\]|\bids?\s*=|\?ids\b|\bbatch\b")
_TTL_GUARD = re.compile(r"(?i)expir|ttl|stale|cache|\bage\b|Date\.now|performance\.now|time\.(?:time|monotonic)|"
                        r"Stopwatch|DateTime\.(?:Now|UtcNow)|Instant\.now|refresh")
_POSTISH = re.compile(r"(?i)['\"]POST['\"]|method\s*:\s*['\"]POST|\.post\s*\(|sendBeacon|PostAsync|"
                      r"\.send\s*\(|\.emit\s*\(|data\s*=")
_CACHE_FILE = re.compile(r"(?i)\bcache|apcu_|memo|lru_cache|redis|\bttl\b|expiresAt|IMemoryCache|@Cacheable|"
                         r"\bstatic\s+\$\w+")


def _awaited(ctx: FileContext, off: int, end: int) -> bool:
    before = ctx.masked[max(0, off - 40):off]
    after = ctx.masked[end:end + 12]
    if ctx.lang == "rust":
        after = ctx.masked[end:end + 80].lstrip()
    return bool(re.search(r"\bawait\s+(?:[\w$.]+\s*\.\s*)?$|\bawait\s*\(?\s*$", before) or after.startswith(".await"))


def _conditional_refresh(ctx: FileContext, off: int, loop: Region) -> bool:
    """The call sits under an ``if`` (inside the loop) whose condition looks like a TTL/cache guard."""
    for r in ctx.index.chain(off):
        if r is loop:
            break
        if r.kind == "block" and r.head.startswith("if") and _TTL_GUARD.search(r.head):
            return True
    # Python: look at the previous lines (if blocks are not regions)
    ln = ctx.line_of(off)
    zone = "\n".join(ctx.index.line_text(i) for i in range(max(1, ln - 3), ln))
    return bool(re.search(r"\bif\b[^\n]*", zone) and _TTL_GUARD.search(zone))


def _gathered(ctx: FileContext, off: int) -> bool:
    for r in ctx.index.chain(off):
        if r.kind == "iter":
            pre = ctx.masked[max(0, r.head_start - 60):r.head_start]
            if re.search(r"(?:Promise\.all(?:Settled)?|asyncio\.gather|Task\.WhenAll|join_all)\s*\(\s*[\w$.]*$", pre):
                return True
    return False


def _remote_in_loop(ctx: FileContext, off: int, end: int, args: str, label: str, is_llm: bool) -> None:
    loops = ctx.loops(off)
    if not loops:
        return
    lp = loops[0]
    if lp.infinite:
        return  # polling loop → GS405
    if is_llm:
        return  # GS901 handles LLM calls
    client_new = _CLIENT_NEW.get(ctx.lang)
    if client_new and re.search(client_new + r"|\bhttp\.Client\s*\{|&http\.Client\b", ctx.index.body(lp)):
        return  # a client is created per iteration → GS404 is the smell to fix first
    callee = re.match(r"([\w$]+)\(\)$", label)
    if client_new and callee:
        for r in ctx.index.iter_regions(("func",)):
            if r.name == callee.group(1) and re.search(client_new, ctx.index.body(r)):
                return  # the callee builds its own client per call → GS404
    names = loop_names(ctx, loops, off)
    iter_names = " ".join(lp.loop_vars) + " " + lp.iterable
    if re.search(r"(?i)chunk|batch|page|slice|window", iter_names):
        return  # already batched
    gathered = _gathered(ctx, off)
    rust_write = ctx.lang == "rust" and bool(re.search(r"(?:\.|::)(?:post|put|patch|delete)\(\)$", label))
    if not depends_on(args, names) and not rust_write:
        if _conditional_refresh(ctx, off, lp):
            return
        ctx.report("GS403", off, conf="high", op=f"{label} identique à chaque itération")
        return
    sends_data = rust_write if ctx.lang == "rust" else _POSTISH.search(ctx.text[off:end + 200][:300])
    if sends_data and _TELEMETRY.search(iter_names):
        ctx.report("GS408", off, conf="high", op=f"{label} par échantillon")
        return
    if gathered:
        ctx.report("GS401", off, conf="low", op=f"{label} par élément (parallélisé)")
        return
    if _BATCH_ARG.search(args):
        ctx.report("GS401", off, conf="high", op=label)
        return
    if _awaited(ctx, off, end) and ctx.lang in JS + ("python", "csharp", "rust") and not lp.extra.get("async_for"):
        if ctx.lang in JS and lp.kind == "iter":
            ctx.report("GS401", off, conf="medium", op=label)
            return
        ctx.report("GS402", off, conf="high")
        return
    ctx.report("GS401", off, conf="high", op=label)


@detector(("GS401", "GS402", "GS403", "GS408"), ALL_CODE)
def remote_calls(ctx: FileContext) -> None:
    lang = ctx.lang
    src = ctx.masked
    http = rx(HTTP_CALL, lang)
    seen: set[int] = set()
    if lang == "rust":
        from .rust_native import rust_http_calls
        for off, end, args, label in rust_http_calls(ctx):
            seen.add(ctx.line_of(off))
            _remote_in_loop(ctx, off, end, args, label, bool(LLM_HINT.search(ctx.text[off:off + 200])))
    elif http:
        for m in http.finditer(src):
            off = m.start()
            paren = src.find("(", m.start(), m.end() + 1)
            args = args_with_holes(ctx, paren) if paren >= 0 else ""
            end = paren + len(args) + 2
            label = m.group(0).split("(")[0].strip() + "()"
            raw = ctx.text[off:off + 300]
            is_llm = bool(LLM_HINT.search(raw[:200]))
            seen.add(ctx.line_of(off))
            _remote_in_loop(ctx, off, end, args, label, is_llm)
            if not ctx.in_loop(off):
                _uncached_fetch(ctx, off, ctx.call_args(paren) if paren >= 0 else "")
    tags = summaries(ctx)
    for m, name in local_calls(ctx, "http"):
        off = m.start()
        if ctx.line_of(off) in seen:
            continue
        fn = ctx.index.named_function(off)
        if fn is not None and fn.name == name:
            continue
        args = args_with_holes(ctx, m.end() - 1)
        end = m.end() + (len(ctx.call_args(m.end() - 1)) if lang == "rust" else len(args)) + 1
        _remote_in_loop(ctx, off, end, args, f"{name}()", "llm" in tags.get(name, set()))
    _telemetry_callbacks(ctx)


def _uncached_fetch(ctx: FileContext, off: int, args: str) -> None:
    """GS403 outside loops: a fixed URL fetched in a function/handler with no cache anywhere in the file."""
    fn = ctx.index.named_function(off) or ctx.index.function(off)
    if fn is None or _CACHE_FILE.search(ctx.text):
        return
    if ctx.lang not in ("php", "python") + JS:
        return
    if ctx.lang != "php" and not ctx.in_handler(off):
        return  # PHP functions run per request; elsewhere only request handlers are known hot paths
    arg = args.strip()
    expr = arg
    vm = re.match(r"^\$?(\w+)$", arg)
    if vm:
        am = None
        for a in re.finditer(r"\$?(?<![\w.])" + re.escape(vm.group(1)) + r"\s*=\s*([^;\n]+)", ctx.masked[fn.head_start:off]):
            am = a
        if am is None:
            return
        expr = am.group(1)
        lits = ctx.index.literals_in(fn.head_start + am.start(1), fn.head_start + am.end(1))
    else:
        paren = ctx.masked.find("(", off)
        lits = ctx.index.literals_in(paren, paren + len(args) + 1)
    if not lits or not any(re.search(r"/[A-Za-z]", lit.value) for lit in lits):
        return
    params = re.findall(r"\$?([A-Za-z_]\w*)", fn.head.split("(", 1)[1] if "(" in fn.head else "")
    dyn = [p for p in params if re.search(r"(?<![\w])\$?" + re.escape(p) + r"\b", expr) and
           not re.search(r"(?i)service|base|origin|host|url|endpoint|api|server|root|client|session|conn", p)]
    if dyn or re.search(r"\$\{|%s|\{\w+\}", " ".join(lit.value for lit in lits)):
        return
    if re.search(r"(?i)['\"]POST['\"]|method\s*:\s*['\"](?:POST|PUT|DELETE)", ctx.text[off:off + 200]):
        return
    ctx.report("GS403", off, conf="medium", detection="heuristic", op="ressource fixe retéléchargée à chaque appel")


def _telemetry_callbacks(ctx: FileContext) -> None:
    if ctx.lang not in JS:
        return
    tags = summaries(ctx)
    send = re.compile(r"\bfetch\s*\(|\bnavigator\.sendBeacon\s*\(|\b\w*(?:socket|ws)\w*\.(?:send|emit)\s*\(|"
                      r"\baxios\.post\s*\(|\.send\s*\(")
    for r in ctx.index.iter_regions(("sensor", "listener", "timer")):
        if r.kind == "listener" and r.extra.get("event") not in ("devicemotion", "deviceorientation", "message", "data",
                                                                 "reading", "change") \
                and not re.search(r"(?i)accelerometer|gyroscope|sensor", r.head):
            continue
        if r.kind == "timer" and (r.extra.get("delay") is None or r.extra["delay"] > 2000):
            continue
        body = ctx.index.body(r)
        m = send.search(body)
        if not m:
            for name in re.findall(r"(?<![\w$.])([\w$]+)\s*\(", body):
                if "http" in tags.get(name, set()):
                    m = re.search(r"(?<![\w$.])" + re.escape(name) + r"\s*\(", body)
                    break
        if m and (r.kind != "timer" or _POSTISH.search(body)):
            ctx.report("GS408", r.start + m.start(), conf="high", op="envoi réseau dans un callback capteur/timer")


# ---------------------------------------------------------------------------------------------------------
# GS404 - new HTTP client / connection per call
# ---------------------------------------------------------------------------------------------------------
_CLIENT_NEW = {
    "python": r"\b(?:http\.client\.)?HTTPS?Connection\s*\(|\brequests\.Session\s*\(|\bhttpx\.(?:Async)?Client\s*\(|"
              r"\baiohttp\.ClientSession\s*\(|\burllib3\.PoolManager\s*\(",
    "csharp": r"\bnew\s+HttpClient\s*[({]",
    "java": r"\bHttpClient\.new(?:HttpClient|Builder)\s*\(|\bnew\s+OkHttpClient\s*\(|\bHttpClients\.create\w*\s*\(|"
            r"\bnew\s+RestTemplate\s*\(",
    "go": r"&?\bhttp\.(?:Client|Transport)\s*\{",
    "rust": r"\b(?:reqwest::)?Client::(?:new|builder)\s*\(",
    "javascript": r"\bnew\s+https?\.Agent\s*\(|\baxios\.create\s*\(",
}
_CLIENT_NEW["typescript"] = _CLIENT_NEW["javascript"]


@detector("GS404", ("python", "csharp", "java", "go", "rust", "javascript", "typescript"))
def gs404(ctx: FileContext) -> None:
    lang = ctx.lang
    idx = ctx.index
    for m in re.finditer(_CLIENT_NEW[lang], ctx.masked):
        off = m.start()
        if lang == "rust" and not m.group().startswith("reqwest::"):
            if not re.search(r"\buse\s+(?:::)?reqwest::(?:blocking::)?Client\s*;", ctx.masked):
                continue
        if ctx.in_loop(off):
            ctx.report("GS404", off, conf="high", op="client créé à chaque itération")
            continue
        fn = idx.named_function(off)
        if fn is None:
            continue
        if re.match(r"(?i)^(main|init|__init__|setup|configure\w*|create\w*client|build\w*|new\w*|get_?client|"
                    r"\w*factory\w*|Program|Startup|ConfigureServices|lifespan|run)$", fn.name):
            continue
        stmt = ctx.statement(off)
        if re.search(r"\b(?:static|this\.|self\.|_\w+\s*=|readonly|private\s+\w+\s+\w+\s*=)", stmt) and \
                not re.search(r"\busing\b", stmt):
            continue
        if lang == "csharp":
            ctx.report("GS404", off, conf="high", op="new HttpClient() par appel")
        elif ctx.in_handler(off):
            ctx.report("GS404", off, conf="high", op="client HTTP créé à chaque requête")
        elif _called_in_loop(ctx, fn.name):
            ctx.report("GS404", off, conf="high", op=f"{fn.name}() crée un client à chaque appel")


def _called_in_loop(ctx: FileContext, name: str) -> bool:
    """``name(…)`` is called inside a loop of application code (program entry points excluded:
    the timing harness of ``main`` is not a hot path of the application)."""
    for m in re.finditer(r"(?<![\w$.])" + re.escape(name) + r"\s*\(", ctx.masked):
        if not ctx.in_loop(m.start()):
            continue
        caller = ctx.index.named_function(m.start())
        if caller is None or caller.name in ("main", "Main", "run", "bench", "benchmark"):
            continue
        return True
    return False


# ---------------------------------------------------------------------------------------------------------
# GS405 - high-frequency polling
# ---------------------------------------------------------------------------------------------------------
_SLEEP = {
    "python": r"\b(?:time\.)?sleep\s*\(\s*([\d.]+)\s*\)|\basyncio\.sleep\s*\(\s*([\d.]+)\s*\)",
    "java": r"\bThread\.sleep\s*\(\s*([\d_]+)L?\s*\)|\bTimeUnit\.SECONDS\.sleep\s*\(\s*(\d+)",
    "csharp": r"\b(?:Thread\.Sleep|Task\.Delay)\s*\(\s*([\d_]+)\s*\)|TimeSpan\.FromSeconds\s*\(\s*([\d.]+)\s*\)",
    "go": r"\btime\.(?:Sleep|NewTicker|Tick)\s*\(\s*(\d+)\s*\*\s*time\.(Millisecond|Second)",
    "rust": r"\bsleep\s*\(\s*Duration::from_(millis|secs)\s*\(\s*(\d+)",
    "php": r"\b(u?sleep)\s*\(\s*(\d+)",
}
_NATIVE_SLEEP = (
    r"\b(?P<api>usleep|Sleep)\s*\(\s*(?P<value>[\d']+)\s*\)|"
    r"\bnanosleep\s*\(\s*&\s*\(\s*struct\s+timespec\s*\)\s*\{\s*(?P<sec>[\d']+)\s*,\s*(?P<nsec>[\d']+)\s*\}|"
    r"\bstd\s*::\s*this_thread\s*::\s*sleep_for\s*\(\s*(?:std\s*::\s*chrono\s*::\s*"
    r"(?P<unit>milliseconds|microseconds|nanoseconds|seconds)\s*[({]\s*(?P<count>[\d']+)\s*[)}]|"
    r"(?P<literal>[\d']+)\s*(?P<suffix>ms|us|ns|s)\s*\))"
)


def _native_sleep_ms(m: re.Match[str]) -> float:
    def number(group: str) -> int:
        return int(m.group(group).replace("'", ""))

    if m.group("api"):
        return number("value") / (1000 if m.group("api") == "usleep" else 1)
    if m.group("sec"):
        return 1000 * number("sec") + number("nsec") / 1_000_000
    ratio = {"milliseconds": 1, "ms": 1, "microseconds": 0.001, "us": 0.001,
             "nanoseconds": 0.000001, "ns": 0.000001, "seconds": 1000, "s": 1000}
    return number("count" if m.group("unit") else "literal") * ratio[m.group("unit") or m.group("suffix")]


@detector(("GS401", "GS405"), C_FAMILY)
def remote_calls_native(ctx: FileContext) -> None:
    reported: set[int] = set()
    for m in rx(HTTP_CALL, ctx.lang).finditer(ctx.masked):
        loops = ctx.loops(m.start())
        if not loops:
            continue
        client = m.groupdict().get("client")
        if client and not native_declaration(ctx, client, r"\bhttplib\s*::\s*(?:SSL)?Client", m.start()):
            continue
        lp = loops[0]
        if lp.infinite or re.match(r"^(?:while|do)\b", lp.head):
            if lp.start in reported:
                continue
            waits = list(re.finditer(_NATIVE_SLEEP, ctx.index.body(lp)))
            if len(waits) == 1 and (ms := _native_sleep_ms(waits[0])) <= 10_000:
                reported.add(lp.start)
                ctx.report("GS405", lp.head_start, conf="high", op=f"requête toutes les {ms:g} ms", ctx_off=lp.start)
        elif not re.search(r"(?i)chunk|batch|page|slice|window", " ".join(lp.loop_vars) + " " + lp.iterable):
            ctx.report("GS401", m.start(), conf="medium" if "curl_easy_perform" in m[0] else "high",
                       op=m[0].split("(")[0].strip() + "()")


def _sleep_ms(lang: str, m: re.Match[str]) -> float | None:
    g = [x for x in m.groups() if x]
    try:
        if lang == "python":
            return float(g[0]) * 1000
        if lang == "java":
            return float(g[0].replace("_", "")) * (1000 if "SECONDS" in m.group(0) else 1)
        if lang == "csharp":
            return float(g[0].replace("_", "")) * (1000 if "FromSeconds" in m.group(0) else 1)
        if lang == "go":
            return float(g[0]) * (1 if g[1] == "Millisecond" else 1000)
        if lang == "rust":
            return float(g[1]) * (1 if g[0] == "millis" else 1000)
        if lang == "php":
            return float(g[1]) / (1000 if g[0] == "usleep" else 0.001)
    except (ValueError, IndexError):
        return None
    return None


@detector(("GS405", "GS702"), JS)
@detector("GS405", tuple(lang for lang in ALL_CODE if lang not in JS))
def polling(ctx: FileContext) -> None:
    lang = ctx.lang
    idx = ctx.index
    tags = summaries(ctx)
    http = rx(HTTP_CALL, lang)

    def fetches(text: str, region: Region | None = None) -> bool:
        if lang == "rust" and region is not None:
            from .rust_native import rust_http_calls
            if any(region.start < off < region.end for off, _, _, _ in rust_http_calls(ctx)):
                return True
        elif http and http.search(text):
            return True
        return any("http" in tags.get(n, set()) for n in re.findall(r"(?<![\w$.])([\w$]+)\s*\(", text))

    if lang in JS:
        has_clear = "clearInterval" in ctx.masked
        has_visibility = bool(re.search(r"visibilitychange|document\.hidden|visibilityState", ctx.masked))
        for r in idx.iter_regions(("timer",)):
            if not r.name.endswith("setInterval"):
                continue
            body = idx.body(r)
            delay = r.extra.get("delay")
            ref = re.match(r"\(\s*([\w$.]+)\s*,", body)
            does_fetch = fetches(body) or bool(ref and "http" in tags.get(ref.group(1).split(".")[-1], set()))
            in_component = idx.in_kind(r.start, ("effect",)) is not None or \
                bool(re.search(r"\b(?:mounted|componentDidMount|onMounted|connectedCallback)\b", ctx.masked))
            at = r.head_start
            if delay is not None and delay < 1000:
                ctx.report("GS702", at, conf="high", op=f"setInterval toutes les {delay} ms")
            elif not has_clear:
                ctx.report("GS702", at, conf="high" if (in_component or does_fetch) else "medium",
                           op="setInterval jamais arrêté (clearInterval absent)")
            elif does_fetch and (delay is None or delay <= 10_000):
                ctx.report("GS405", at, conf="high", op=f"fetch toutes les {delay or '?'} ms par setInterval")
            elif does_fetch and not has_visibility and delay is not None and delay < 60_000:
                ctx.report("GS702", at, conf="low", op="timer actif même onglet caché (pas de visibilitychange)")
        # recursive setTimeout polling
        for r in idx.iter_regions(("func",)):
            body = idx.body(r)
            if r.name and re.search(r"\bsetTimeout\s*\(\s*" + re.escape(r.name) + r"\s*,\s*(\d+)", body) and fetches(body):
                d = int(re.search(r"\bsetTimeout\s*\(\s*" + re.escape(r.name) + r"\s*,\s*(\d+)", body).group(1))
                if d <= 10_000:
                    ctx.report("GS405", r.head_start, conf="medium", op=f"polling récursif toutes les {d} ms")
        return
    sl = _SLEEP.get(lang)
    for r in idx.iter_regions(("loop",)):
        if not r.infinite and not re.match(r"^while\b", r.head):
            continue
        body = idx.body(r)
        if not fetches(body, r):
            continue
        ms = None
        if sl:
            sm = re.search(sl, body)
            if sm:
                ms = _sleep_ms(lang, sm)
        if ms is not None and ms <= 10_000:
            ctx.report("GS405", r.head_start, conf="high", op=f"requête toutes les {ms:g} ms", ctx_off=r.start)
        elif ms is None and r.infinite:
            ctx.report("GS405", r.head_start, conf="medium", op="requêtes en boucle continue", ctx_off=r.start)


# ---------------------------------------------------------------------------------------------------------
# GS407 - no compression / cache headers
# ---------------------------------------------------------------------------------------------------------
@detector("GS407", JS + ("csharp", "python"))
def gs407(ctx: FileContext) -> None:
    src = ctx.masked
    if ctx.lang in JS:
        for m in re.finditer(r"\bexpress\.static\s*\(", src):
            args = ctx.call_args(m.end() - 1)
            if not re.search(r"maxAge|immutable|setHeaders|cacheControl", args):
                ctx.report("GS407", m.start(), conf="medium", detection="heuristic",
                           op="express.static sans maxAge/immutable")
        em = re.search(r"\bexpress\s*\(\s*\)", src)
        if em and ".listen" in src and "compression" not in src and "shrink-ray" not in src:
            ctx.report("GS407", em.start(), conf="low", detection="heuristic", op="pas de middleware compression")
        cm = re.search(r"\bcreateServer\s*\(", src)
        if cm and re.search(r"\bcreateReadStream\s*\(|\breadFile(?:Sync)?\s*\(", src) and \
                re.search(r"(?i)text/css|javascript|image/|\.css|\.js['\"]", ctx.text) and \
                not re.search(r"(?i)cache-control|etag|last-modified", ctx.text):
            ctx.report("GS407", cm.start(), conf="low", detection="heuristic", op="fichiers statiques sans Cache-Control")
    elif ctx.lang == "csharp":
        for m in re.finditer(r"\.\s*UseStaticFiles\s*\(\s*\)", src):
            ctx.report("GS407", m.start(), conf="medium", detection="heuristic", op="UseStaticFiles sans Cache-Control")
        bm = re.search(r"\bWebApplication\.CreateBuilder\s*\(", src)
        if bm and "ResponseCompression" not in src and re.search(r"\.Map(?:Get|Post)\s*\(", src):
            ctx.report("GS407", bm.start(), conf="low", detection="heuristic", op="pas de compression des réponses")
    else:
        for m in re.finditer(r"\bsend_(?:file|from_directory)\s*\(", src):
            if "max_age" not in ctx.call_args(m.end() - 1):
                ctx.report("GS407", m.start(), conf="low", detection="heuristic", op="send_file sans max_age")
