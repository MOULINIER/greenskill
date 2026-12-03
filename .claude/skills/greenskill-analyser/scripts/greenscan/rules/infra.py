"""Infrastructure rules: GS801 (heavy container image), GS802 (development settings shipped to production)."""
from __future__ import annotations

import re

from ..registry import FileContext, detector

_FULL_IMAGES = re.compile(r"^(?:docker\.io/)?(?:library/)?(node|python|ruby|golang|openjdk|eclipse-temurin|amazoncorretto|"
                          r"maven|gradle|php|perl|rust|elixir|haskell|julia|r-base|ubuntu|debian|centos|fedora|"
                          r"mcr\.microsoft\.com/dotnet/sdk|buildpack-deps)(?::([\w.\-]+))?(?:@\S+)?$", re.I)
_LIGHT_TAG = re.compile(r"slim|alpine|distroless|minimal|chiseled|busybox|scratch|jre|runtime|nanoserver|micro", re.I)


def _instructions(text: str) -> list[tuple[int, str, str]]:
    """``(offset, KEYWORD, arguments)`` with line continuations joined."""
    out = []
    for m in re.finditer(r"^[ \t]*([A-Za-z]+)[ \t]+((?:[^\n]*\\[ \t]*\n)*[^\n]*)", text, re.M):
        kw = m.group(1).upper()
        if kw.startswith("#"):
            continue
        out.append((m.start(1), kw, re.sub(r"\\[ \t]*\n", " ", m.group(2))))
    return out


@detector(("GS801", "GS802"), ("dockerfile",))
def dockerfile(ctx: FileContext) -> None:
    ins = [i for i in _instructions(ctx.masked) if not ctx.masked[i[0]:i[0] + 1] == "#"]
    froms = [i for i, (_, kw, _) in enumerate(ins) if kw == "FROM"]
    if not froms:
        return
    final = froms[-1]
    stage_names = {a.split()[-1].lower() for _, kw, a in ins if kw == "FROM" and re.search(r"\sAS\s", a, re.I)}
    for i, (off, kw, args) in enumerate(ins):
        in_final = i >= final
        if kw == "FROM" and in_final:
            image = args.split()[0] if args.split() else ""
            if image.startswith("--platform"):
                image = args.split()[1] if len(args.split()) > 1 else ""
            if image.lower() in stage_names or image.lower() == "scratch":
                continue
            fm = _FULL_IMAGES.match(image)
            tag = (fm.group(2) or "") if fm else image.split(":", 1)[1] if ":" in image else ""
            if fm and not _LIGHT_TAG.search(tag):
                what = "non épinglée (:latest)" if tag in ("", "latest") else f"complète ({image})"
                ctx.report("GS801", off, conf="high", op=f"image de base {what} pour l'étape finale")
            elif not fm and (tag == "latest" or (":" not in image and "@" not in image and "$" not in image)) and \
                    not _LIGHT_TAG.search(image):
                ctx.report("GS801", off, conf="low", op=f"image {image} non épinglée (:latest)")
        if kw != "RUN":
            continue
        if in_final:
            if re.search(r"\bnpm\s+(?:install|i)\b(?![^&;|]*(?:--production|--omit[= ]dev|--only[= ]prod))", args):
                ctx.report("GS801", off, conf="high", op="npm install dans l'image finale (devDependencies incluses)")
            elif re.search(r"\bnpm\s+ci\b(?![^&;|]*(?:--production|--omit[= ]dev|--only[= ]prod))", args) and \
                    len(froms) == 1 and not re.search(r"npm\s+(?:prune|run\s+build)", " ".join(a for _, _, a in ins)):
                ctx.report("GS801", off, conf="medium", op="npm ci sans --omit=dev dans l'image finale")
            if re.search(r"\byarn(?:\s+install)?\s*(?:$|&&|;)", args) and "--production" not in args:
                ctx.report("GS801", off, conf="medium", op="yarn install avec les dépendances de dev")
            if re.search(r"\bpip3?\s+install\b", args) and "--no-cache-dir" not in args and \
                    not re.search(r"PIP_NO_CACHE_DIR", ctx.text):
                ctx.report("GS801", off, conf="medium", op="pip install sans --no-cache-dir")
            if re.search(r"\bapt-get\s+install\b", args):
                if "--no-install-recommends" not in args:
                    ctx.report("GS801", off, conf="medium", op="apt-get install sans --no-install-recommends")
                elif "/var/lib/apt/lists" not in args:
                    ctx.report("GS801", off, conf="low", op="cache apt conservé dans la couche")
        # GS802 — build flags
        if re.search(r"--source-?map\b(?!\s*=\s*false)|GENERATE_SOURCEMAP=true|--devtool[= ]\S*source-map|"
                     r"\bnpm\s+run\s+(?:build:)?dev\b|--mode[= ]development\b|--configuration[= ]Debug\b|"
                     r"-c\s+Debug\b", args):
            ctx.report("GS802", off, conf="high", op="build de développement / sourcemaps dans l'image")
    for off, kw, args in ins:
        if kw in ("ENV", "ARG"):
            for m in re.finditer(r"\b(NODE_ENV|ASPNETCORE_ENVIRONMENT|DOTNET_ENVIRONMENT|FLASK_ENV|APP_ENV|RAILS_ENV|"
                                 r"RACK_ENV|MIX_ENV|SPRING_PROFILES_ACTIVE|ENVIRONMENT|ENV)(?:\s*=\s*|\s+)[\"']?"
                                 r"(development|dev|debug|Development|Debug|DEV)\b[\"']?|"
                                 r"\b(DEBUG|FLASK_DEBUG|APP_DEBUG|DJANGO_DEBUG|WP_DEBUG)(?:\s*=\s*|\s+)[\"']?"
                                 r"(1|true|True|TRUE|on)\b", args):
                ctx.report("GS802", off, conf="high" if kw == "ENV" else "medium",
                           op=f"{m.group(1) or m.group(3)}={m.group(2) or m.group(4)}")
        if kw in ("CMD", "ENTRYPOINT"):
            if re.search(r"\bnodemon\b|\bnpm[\"',\s]+(?:run[\"',\s]+)?(?:dev|start:dev)\b|--reload\b|"
                         r"flask[\"',\s]+run[^\n]*--debug|runserver\b|dotnet[\"',\s]+watch|--inspect\b", args):
                ctx.report("GS802", off, conf="high", op="serveur de développement (rechargement à chaud/debug)")


# ---------------------------------------------------------------------------------------------------------
# GS802 in code and configuration files
# ---------------------------------------------------------------------------------------------------------
@detector("GS802", ("python",))
def gs802_python(ctx: FileContext) -> None:
    src = ctx.masked
    for m in re.finditer(r"\.run\s*\([^)]*\bdebug\s*=\s*True\b", src):
        ctx.report("GS802", m.start(), conf="high", op="app.run(debug=True)")
    if re.search(r"(?:^|[\\/])settings(?:[\\/]|\.py$)|settings\.py$|config\.py$", ctx.rel):
        for m in re.finditer(r"^DEBUG\s*=\s*True\b", src, re.M):
            ctx.report("GS802", m.start(), conf="medium", op="DEBUG = True")
    for m in re.finditer(r"\buvicorn\.run\s*\([^)]*\breload\s*=\s*True", src):
        ctx.report("GS802", m.start(), conf="medium", op="uvicorn reload=True")


@detector("GS802", ("javascript", "typescript"))
def gs802_js(ctx: FileContext) -> None:
    src = ctx.masked
    name = ctx.rel.rsplit("/", 1)[-1].lower()
    if re.match(r"webpack\.(?:prod|production)\.|webpack\.config\.", name):
        for m in re.finditer(r"\bmode\s*:\s*([\"'])", src):
            lit = ctx.literal_at(m.end() - 1)
            if lit and lit.value == "development":
                ctx.report("GS802", m.start(), conf="medium", op="webpack mode: 'development'")
        if "prod" in name:
            for m in re.finditer(r"\bdevtool\s*:\s*([\"'])", src):
                lit = ctx.literal_at(m.end() - 1)
                if lit and re.search(r"eval|inline", lit.value):
                    ctx.report("GS802", m.start(), conf="medium", op=f"devtool: '{lit.value}' en production")
    if re.match(r"vite\.config\.|next\.config\.", name):
        for m in re.finditer(r"\b(?:sourcemap|productionBrowserSourceMaps)\s*:\s*true\b", src):
            ctx.report("GS802", m.start(), conf="medium", op="sourcemaps publiés en production")


@detector("GS802", ("csharp",))
def gs802_csharp(ctx: FileContext) -> None:
    src = ctx.masked
    for m in re.finditer(r"\.\s*UseDeveloperExceptionPage\s*\(", src):
        if re.search(r"IsDevelopment\s*\(\s*\)", src[max(0, m.start() - 300):m.start()]):
            continue
        ctx.report("GS802", m.start(), conf="medium", op="UseDeveloperExceptionPage() sans garde IsDevelopment()")
    for m in re.finditer(r"\.\s*(?:EnableSensitiveDataLogging|EnableDetailedErrors)\s*\(\s*\)", src):
        if re.search(r"IsDevelopment\s*\(\s*\)|#if\s+DEBUG", src[max(0, m.start() - 400):m.start()]):
            continue
        ctx.report("GS802", m.start(), conf="low", op="journalisation EF détaillée sans garde d'environnement")


@detector("GS802", ("go",))
def gs802_go(ctx: FileContext) -> None:
    for m in re.finditer(r"\bgin\.SetMode\s*\(\s*gin\.DebugMode\s*\)", ctx.masked):
        ctx.report("GS802", m.start(), conf="medium", op="gin.DebugMode")


@detector("GS802", ("php",))
def gs802_php(ctx: FileContext) -> None:
    for m in re.finditer(r"\bini_set\s*\(\s*['\"]display_errors['\"]\s*,\s*['\"]?(?:1|On|on|true)\b", ctx.text):
        ctx.report("GS802", m.start(), conf="low", op="display_errors activé")


@detector("GS802", ("config",), segments=("config",))
def gs802_config(ctx: FileContext) -> None:
    name = ctx.rel.rsplit("/", 1)[-1].lower()
    text = ctx.text
    if name.startswith(".env"):
        if re.search(r"\.(?:example|sample|dist|template|local|development|dev|test)$", name):
            return
        for m in re.finditer(r"^(APP_DEBUG|DEBUG|FLASK_DEBUG|DJANGO_DEBUG)\s*=\s*[\"']?(true|1|on|True)\b", text, re.M):
            ctx.report("GS802", m.start(), conf="medium", op=f"{m.group(1)}={m.group(2)}")
        for m in re.finditer(r"^(APP_ENV|NODE_ENV|FLASK_ENV|ASPNETCORE_ENVIRONMENT)\s*=\s*[\"']?(development|dev|local)\b",
                             text, re.M):
            ctx.report("GS802", m.start(), conf="medium", op=f"{m.group(1)}={m.group(2)}")
    elif name.startswith("application") and not re.search(r"-(?:dev|local|test)\.", name):
        for m in re.finditer(r"^\s*(spring\.jpa\.show-sql|show-sql)\s*[:=]\s*true\b", text, re.M):
            ctx.report("GS802", m.start(), conf="medium", op="show-sql=true")
        for m in re.finditer(r"^\s*logging\.level\.root\s*[:=]\s*(DEBUG|TRACE)\b", text, re.M | re.I):
            ctx.report("GS802", m.start(), conf="medium", op=f"logging.level.root={m.group(1)}")
    elif name.startswith("appsettings") and not re.search(r"\.development\.json$", name):
        for m in re.finditer(r"\"Default\"\s*:\s*\"(Debug|Trace)\"", text):
            ctx.report("GS802", m.start(), conf="low", op=f"niveau de log {m.group(1)} par défaut")
    elif re.match(r"(?:docker-)?compose", name):
        for m in re.finditer(r"\b(NODE_ENV|ASPNETCORE_ENVIRONMENT|FLASK_ENV|APP_ENV)\s*[:=]\s*[\"']?(development|dev)\b",
                             text):
            if re.search(r"(?i)override|dev", name):
                continue
            ctx.report("GS802", m.start(), conf="low", op=f"{m.group(1)}={m.group(2)}")
