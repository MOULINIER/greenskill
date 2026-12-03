# GreenSkill - Contrats d'interface (source de vérité pour tous les agents)

> Tout agent qui travaille sur ce dépôt DOIT respecter ce document. Si un contrat est ambigu, choisir
> l'interprétation la plus simple et la documenter dans `docs/decisions.md` (append-only).
> Ne jamais modifier un dossier appartenant à un autre workstream (voir §0).

## 0. Arborescence et propriété des dossiers

```
.claude/skills/greenskill-analyser/      WS-F (skill principal : audit + correction)
  SKILL.md
  references/                            généré par tools/build_kb.py (WS-B) + docs méthodo (WS-F)
  scripts/greenscan.py                   WS-A  point d'entrée CLI (stdlib only)
  scripts/greenscan/                     WS-A  package du scanner
  scripts/greenscan/rules.json           généré par tools/build_kb.py (WS-B) - NE PAS éditer à la main
  scripts/greenbench.py                  WS-D  mesure avant/après (copie autonome de bench/ pour le skill)
tools/validate_dataset.py                orchestrateur - TOUT agent C*/E* doit le passer avant de rendre
eval/heldout/                            WS-G  corpus réel (repos publics Nuit de l'Info) + étiquetage
kb/rules/GSxxx.toml                      WS-B  base de connaissances (1 fichier par règle)
kb/libs/heavy-deps.toml                  WS-B  dépendances lourdes -> alternatives légères
tools/build_kb.py                        WS-B
dataset/cases/<lang>/<GSxxx>-<slug>/     WS-C* micro-cas bad/good
dataset/traps/<lang>/<slug>/             WS-C* pièges (faux positifs attendus = 0)
dataset/apps/<app>/                      WS-E* applis "sujet national" avec défauts semés
bench/                                   WS-D  harnais de mesure + modèle énergie
eval/                                    WS-G  évaluation scanner + A/B LLM
docs/                                    orchestrateur (+ docs/research par l'agent recherche)
```

Langages cibles (codes utilisés partout) : `python`, `javascript`, `typescript`, `java`, `csharp`,
`go`, `c`, `cpp`, `rust`, `php`, `sql`, `html`, `css`, `dockerfile`.
Runtimes disponibles sur la machine de dev (Windows 11) : Python 3.14 (`py`), Node 26 (exécute le
TypeScript nativement par type-stripping), Java 21 (`java Fichier.java` source-launch), .NET 10
(`dotnet run fichier.cs` file-based apps), Go 1.27, Rust 1.98. Les cas C et C++ utilisent GCC ou Clang.
Le validateur signale par un avertissement les compilateurs manquants. Les cas PHP restent statiques.

## 1. Identifiants de règles (concepts transverses aux langages)

Un ID = un **concept** d'anti-pattern, décliné par langage. Catégories :
1xx CPU/algorithmique · 2xx mémoire · 3xx E/S fichiers & logs · 4xx réseau/API · 5xx base de données ·
6xx front-end/web · 7xx inactivité/polling/concurrence · 8xx build/infra/dépendances · 9xx IA/LLM.

| ID | Titre court | Langages principaux |
|---|---|---|
| GS101 | Concaténation de chaînes dans une boucle | tous |
| GS102 | Recherche linéaire dans une boucle (`in list`, `contains`, `indexOf`, `includes`) → set/map | tous |
| GS103 | Regex compilée/construite dans une boucle | py, js/ts, java, cs, go, php |
| GS104 | Appel coûteux dans la condition de boucle (`count()`, `strlen`, `.Count()`, `querySelectorAll`) | php, cs, js, java, c-like |
| GS105 | Boucles imbriquées pour jointure/appariement (O(n·m)) → index hash | tous |
| GS106 | Tri complet pour obtenir min/max/premier | tous |
| GS107 | Énumération multiple / matérialisation LINQ-Stream inutile (`Count()>0`, `ToList()` en boucle) | cs, java |
| GS108 | Exceptions utilisées comme contrôle de flux en boucle (parse dans try) | java, cs, py |
| GS109 | Boxing / types enveloppes dans boucle chaude | java, cs |
| GS110 | Objet coûteux instancié dans une boucle (formatter, ObjectMapper, Random, MessageDigest, Intl.*) | tous |
| GS111 | Récursion redondante sans mémoïsation | tous |
| GS113 | Copie profonde par sérialisation (`JSON.parse(JSON.stringify())`, `deepcopy` en boucle) | js/ts, py |
| GS114 | Accumulation par recopie (spread/concat dans boucle ou reduce, `lst = lst + [x]`) → O(n²) | js/ts, py |
| GS115 | Retrait/insertion en tête de liste en boucle (`shift()`, `pop(0)`, `insert(0,`) → deque | js/ts, py, java |
| GS120 | Copie d'une chaîne ou d'un vecteur invariant pour un emprunt en boucle | rust |
| GS121 | Chaîne temporaire formatée pour un ajout dans une chaîne en boucle | rust |
| GS122 | Clone temporaire d'un `Arc` pour accéder à sa référence en boucle | rust |
| GS123 | Verrouillage répété d'un mutex accessible exclusivement | rust |
| GS117 | Conteneur C++ passé par valeur pour des lectures scalaires | cpp |
| GS118 | Élément non trivial recopié dans un range-for | cpp |
| GS201 | Lecture complète en mémoire d'un fichier/flux potentiellement gros puis découpage → streaming | tous |
| GS202 | Collection/builder sans capacité initiale alors que la taille est connue | java, cs, go, rust |
| GS203 | Matérialisation inutile (liste au lieu de générateur/itérateur, `.ToList()` avant foreach) | py, cs, java, js |
| GS204 | Croissance non bornée (cache global sans éviction, listeners jamais retirés) | tous |
| GS206 | Croissance de tampon par pas constant dans une boucle | c |
| GS301 | Ouverture/lecture du même fichier (ou config) dans une boucle / à chaque requête | tous |
| GS302 | E/S non bufferisées (écriture octet par octet, FileReader sans Buffered, Go sans bufio) | java, cs, go, rust, py |
| GS303 | E/S bloquante synchrone dans contexte async/handler (`readFileSync`, `requests` dans `async def`, `time.sleep`) | js/ts, py, cs |
| GS304 | Logs/prints dans une boucle chaude ou formatage eager des logs | tous |
| GS305 | Vidage explicite d’un flux à chaque ligne dans une boucle | cpp |
| GS401 | Appel HTTP/web service dans une boucle (N+1 API) → endpoint batch / cache | tous |
| GS402 | `await` séquentiels indépendants dans une boucle | js/ts, py, cs |
| GS403 | Appel distant répété sans cache (même ressource à chaque requête) | tous |
| GS404 | Nouveau client HTTP/connexion par appel (pas de réutilisation du pool/TLS) | py, cs, java, go, js |
| GS405 | Polling à haute fréquence (setInterval/sleep court + fetch) → SSE/WebSocket/ETag/backoff | js/ts, py, tous |
| GS406 | Sur-transfert : endpoint qui renvoie tout (pas de pagination/champs/compression) | tous |
| GS501 | Requête SQL/ORM dans une boucle (N+1) | tous |
| GS502 | `SELECT *` | sql + chaînes SQL embarquées |
| GS503 | Filtrage/agrégation côté application au lieu de la base (`len(all())`, findAll().filter) | tous |
| GS504 | Insertions unitaires en boucle sans batch/transaction | tous |
| GS505 | Requête de liste sans LIMIT/pagination | sql + ORM |
| GS506 | Prédicat non sargable (`LIKE '%x'`, fonction sur colonne dans WHERE) | sql |
| GS507 | Connexion BDD ouverte par appel/itération (pas de pool) | tous |
| GS508 | `ORDER BY RAND()` / `COUNT(*)` pour tester l'existence | sql |
| GS601 | Images non optimisées (pas de lazy, pas de dimensions, format non moderne, fichier lourd) | html, jsx, fichiers |
| GS602 | Dépendance lourde importée entièrement (moment, lodash, jquery, icon packs) | js/ts |
| GS603 | Vidéo/GIF en autoplay ou animation lourde | html, css |
| GS604 | Manipulation DOM en boucle / layout thrashing / `innerHTML +=` | js/ts |
| GS605 | `useEffect` sans tableau de dépendances qui fetch / setState → boucle de rendus | jsx/tsx |
| GS606 | Polices web lourdes (nombreuses graisses, pas woff2, pas font-display) | html, css |
| GS607 | Listeners scroll/resize/input sans debounce/throttle ni passive ; recherche à la frappe | js/ts |
| GS609 | Scripts tiers / trackers multiples | html |
| GS610 | Animation CSS de propriétés de layout ou infinie | css |
| GS701 | Attente active (busy-wait, spin) | tous |
| GS702 | Timers jamais arrêtés / trop fréquents / actifs onglet caché | js/ts |
| GS703 | Thread créé par tâche au lieu d'un pool | java, cs, py |
| GS704 | Capteurs/GPS haute précision en continu (`watchPosition` enableHighAccuracy, devicemotion permanent) | js/ts |
| GS705 | Attente GPU synchrone dans le rendu répété | c, cpp |
| GS801 | Image Docker lourde / pas de multi-stage / cache non nettoyé | dockerfile |
| GS802 | Mode debug / dev en production (DEBUG=True, sourcemaps, NODE_ENV) | tous |
| GS901 | Appel LLM/IA dans une boucle sans batch/cache, sans `max_tokens`, modèle surdimensionné | py, js/ts |
| GS902 | Pas de cache pour des appels IA déterministes/répétés | py, js/ts |
| GS205 | Rétention de données non bornée (télémétrie brute conservée indéfiniment, pas de TTL/sous-échantillonnage) | tous (llm) |
| GS407 | Pas de compression / pas d'en-têtes de cache sur assets statiques et réponses API | js/ts, py, cs, java, php |
| GS408 | Télémétrie bavarde : 1 requête par échantillon capteur → batch, sous-échantillonnage, delta | tous |
| GS509 | Colonne utilisée en WHERE/JOIN/ORDER BY sans index déclaré dans le schéma | sql (heuristique) |
| GS510 | Curseur T-SQL / traitement ligne à ligne / UDF scalaire dans un prédicat | sql |
| GS511 | ORM : suivi des modifications inutile en lecture (EF `AsNoTracking`), chargement paresseux N+1, `Include` cartésien, `ToList()` avant `Where` | cs, java, py, php |
| GS611 | Fichiers assets lourds sur disque (image > 200 Ko, non WebP/AVIF, police non woff2) | fichiers |
| GS612 | `<script>` bloquant sans defer/async ; import complet Bootstrap/FontAwesome | html |

Les IDs sont **stables** : on peut en ajouter (GS116, GS611…) mais jamais renuméroter.

## 2. Format d'un finding (sortie JSON du scanner)

```json
{
  "tool": "greenscan", "version": "1.0.0",
  "root": "chemin/analysé",
  "stats": {"files": 12, "loc": 3400, "duration_ms": 180, "languages": {"python": 5}},
  "coverage": {"supported_loc": 3400, "unsupported_loc": 0, "ratio": 1.0, "unsupported_by_ext": {}},
  "score": {"grade": "C", "value": 61.5, "debt_points": 42, "per_kloc": 12.3, "representative": true},
  "findings": [
    {
      "rule": "GS101", "title": "Concaténation de chaînes dans une boucle",
      "category": "cpu", "severity": "major",          // blocker|critical|major|minor|info
      "confidence": "high",                             // high|medium|low
      "language": "python", "file": "src/app.py",       // chemin relatif à root, séparateur '/'
      "line": 12, "end_line": 14, "column": 9,          // 1-based
      "message": "…", "snippet": "…",
      "fix": "…courte recette de correction…",
      "impact": {"cpu": 3, "memory": 2, "io": 0, "network": 0}, // 0..3
      "refs": {"creedengo": ["GCI…"], "rgesn": ["…"], "bp115": ["…"]},
      "detection": "static",                            // static|heuristic
      "context": {"function": "export_csv", "loop_line": 10, "in_handler": true},
      "fingerprint": "…"                                // sha1(rule|file|snippet sans espaces) - PAS de n° de ligne
    }
  ]
}
```
`snippet` : ≤ 3 lignes, ≤ 240 caractères. Sévérité → SARIF : blocker/critical→error, major→warning, minor/info→note.
Énumération unique des catégories partout : `cpu|memory|io|network|db|frontend|idle|infra|ai`.

Suppression en ligne : commentaire `greenskill: ignore` ou `greenskill: ignore GS101,GS102` sur la ligne
du finding ou la ligne précédente.

## 3. Base de connaissances `kb/rules/GSxxx.toml` (TOML, lu par `tomllib`)

```toml
id = "GS101"
title = "Concaténation de chaînes dans une boucle"
title_en = "String concatenation in a loop"
category = "cpu"                 # cpu|memory|io|network|db|frontend|idle|infra|ai
severity = "major"
detection = "static"             # static (scanner fiable) | heuristic | llm (revue humaine/IA seulement)
languages = ["python","javascript","typescript","java","csharp","go","rust","php"]
complexity = "O(n²) → O(n)"
impact = { cpu = 3, memory = 2, io = 0, network = 0 }
why = """Explication mécanique (copies, allocations, GC…)"""
fix = """Recette de correction générale"""
when_not_to_fix = """Cas où c'est acceptable (faux positifs légitimes)"""
measured = "dataset/cases/python/GS101-string-concat"   # cas de référence (gain mesuré par bench)
refs = { creedengo = ["…"], rgesn = ["…"], bp115 = ["…"], other = ["url"] }

[[examples]]
language = "csharp"
bad = '''…'''
good = '''…'''
```

### 3bis. `scripts/greenscan/rules.json` (généré par B, consommé par A - métadonnées SEULEMENT)
La logique de détection vit dans le code du scanner ; A livre un stub `rules.json` pour ne jamais attendre B.
```json
{"schema":1,"rules":{"GS101":{"title":"…","title_en":"…","category":"cpu","severity":"major",
 "detection":"static","languages":["python"],"fix":"…","impact":{"cpu":3,"memory":2,"io":0,"network":0},
 "refs":{"creedengo":[],"rgesn":[],"bp115":[]}}}}
```

## 4. Dataset micro-cas `dataset/cases/<lang>/<GSxxx>-<slug>/`

- `bad.<ext>` et `good.<ext>` (Java : `Bad.java` / `Good.java`, une classe publique du même nom).
- **Programmes autonomes et exécutables**. Les cas PHP/SQL/HTML/CSS/Dockerfile et certains motifs d'API natives sont statiques.
  - argument CLI unique : taille de travail `N` (entier) ; défaut raisonnable si absent ;
  - affichent sur stdout exactement deux lignes : `checksum=<valeur déterministe>` et
    `kernel_ns=<durée en ns du noyau mesuré, hors démarrage>` ;
  - `bad` et `good` DOIVENT produire le **même checksum** pour un même N (équivalence fonctionnelle) ;
  - aucune dépendance externe (stdlib seulement ; Python : `sqlite3` OK ; Node : `node:sqlite` OK) ;
  - les cas réseau utilisent un serveur HTTP local lancé par le programme lui-même (thread) avec latence
    simulée fixe (ex. 2 ms), jamais Internet ;
  - déterministes (graine fixe), durée `good` ≥ ~50 ms pour la valeur de N par défaut de bench.
- **Interdit** : commentaires-indices dans le code (`BAD`, `GOOD`, `N+1`, `smell`, `anti-pattern`, `slow`,
  `inefficient`, `optimi`, `fix`, nom de règle `GSxxx`) - le validateur les rejette. Le code doit ressembler
  à du vrai code applicatif (noms métier : musée, sessions de surf, capteurs…).
- Mesure in-process : W=3 itérations d'échauffement puis R=7 itérations mesurées du noyau ; `kernel_ns`
  = médiane des R. Checksum = entier imprimé en hexadécimal, calculé de façon **indépendante de l'ordre**
  (trier avant de hacher ; attention à l'ordre aléatoire des maps Go) et sans flottants non arrondis.
- Le `bad` à la plus grande taille de `bench_n` doit tenir en < 10 s ; cas réseau : `bench_n` petits.
- `case.toml` :
```toml
rule = "GS101"
language = "python"
title = "…"
description = "…"            # contexte réaliste (ex. export CSV des sessions de surf)
runnable = true
bench_n = [1000, 10000, 100000]   # tailles pour la courbe de passage à l'échelle
default_n = 10000                 # utilisé par le validateur (petit) et le bench
timeout_s = 10
build = "none"                    # none|javac|go|dotnet|gcc|g++|rustc  (compilation hors mesure)
myth = false                 # true si la mesure montre que le « mauvais » code n'est PAS plus lent sur ce
                             # runtime (ex. += sur chaînes en V8) : on garde le cas, on documente honnêtement
                             # dans `note`, et la KB nuance la règle. L'honnêteté des chiffres prime.
note = ""
[[expected]]                 # findings attendus dans bad.* (au moins 1)
file = "bad.py"
line = 12                    # ligne où le scanner doit signaler (tolérance ±2 lignes)
rule = "GS101"
# good.* : aucun finding de `rule` attendu (et idéalement aucun finding du tout)
```
- Pièges `dataset/traps/<lang>/<slug>/` : `code.<ext>` + `case.toml` (sans `[[expected]]`, avec
  `trap_for = ["GS101"]` et `why_ok = "…"`) - code qui *ressemble* à un anti-pattern mais est correct
  (concat de 3 constantes, `in` sur un set, regex constante hors boucle, boucle de 3 itérations…).

## 5. Applis « sujet national » `dataset/apps/<app>/`

- `README.md` (scénario, quel sujet 2026 elle simule), code dans `src/`,
- `GROUND_TRUTH.toml` (JAMAIS copié dans les bacs à sable d'éval ; aucun commentaire-indice dans `src/`) :
```toml
[[smell]]
id = "musee-03"
rule = "GS501"
file = "src/…"
line = 42
detection = "static"      # static (le scanner doit le voir) | llm (seule une revue IA peut le voir)
metric = "sql_queries"    # métrique du scénario qui doit baisser une fois corrigé
note = "…"
```
  ~12 défauts par appli dont ≥ 40 % `detection = "llm"` (architecture, cache, polling, pagination…).
- **Instrumentation obligatoire** : l'appli compte requêtes SQL, appels HTTP sortants, octets in/out, et
  expose ces compteurs (ex. endpoint `/__metrics` ou fichier) pour `run_scenario.py`.
- Ports fixes : musée 8101, explorateur 8102, surf 8103 (surcharge `--port`), timeout global 120 s.
- `scenario.*` : script de charge déterministe qui exerce l'appli (sans réseau externe) et imprime
  `checksum=…` (sorties fonctionnelles) + métriques ; sert de **test de non-régression** et de **bench** :
  une correction n'est valide que si le checksum est identique.
- `run_scenario.py` (Python stdlib) : lance l'appli si nécessaire, exécute le scénario, imprime un JSON
  `{"checksum":"…","wall_ms":0,"server_cpu_ms":0,"client_cpu_ms":0,"peak_commit_mb":0,"requests":0,
  "bytes_out":0,"bytes_in":0,"sql_queries":0,"http_out":0}`.

## 6. CLI du scanner (WS-A)

```
py .claude/skills/greenskill-analyser/scripts/greenscan.py [PATHS…]
   --format text|brief|json|sarif|md   (défaut text ; brief = 1 ligne/finding groupé par fichier, pour le LLM)
   --top N  (n'affiche que les N findings les plus impactants)   -o FICHIER
   --rules GS101,GS5*   --exclude GLOB   --min-confidence low|medium|high
   --changed [REF]      (fichiers modifiés vs git REF, défaut HEAD)
   --baseline ancien.json  (n'affiche que les nouveaux findings + delta de score)
   --fail-on major      (code retour 1 si ≥ sévérité)
   --explain GS101      (affiche la fiche KB de la règle)
   --list-rules [--format json]  → matrice {règle: [langages implémentés]} (l'éval ne mesure le rappel que là)
   --hook               (mode hook PostToolUse : lit le JSON stdin, scanne le fichier édité, n'émet que les
                         NOUVEAUX findings high/major+ en additionalContext, < 300 ms, exit 0)
```
Python ≥ 3.10, **stdlib uniquement** (tree-sitter optionnel si importable, jamais requis), Windows/Linux/macOS,
< 2 s pour 20 kLOC. `sys.stdout.reconfigure(encoding="utf-8")`, lecture `errors="replace"`, CRLF géré.
Extensions : .py · .js/.mjs/.cjs/.jsx → javascript · .ts/.mts/.tsx → typescript · .vue/.svelte/.astro (blocs
`<script>` extraits avec décalage de lignes) · .java · .cs · .cshtml/.razor (light) · .go · .rs · .php ·
.blade.php/.twig (light) · .sql · .html/.htm · .css/.scss · Dockerfile · fichiers binaires assets (GS611 par taille).
Sources natives : .c → C, .cpp/.cc/.cxx/.c++/.hpp/.hh/.hxx/.h++/.ipp/.inl/.tpp → C++.
Un fichier .h est analysé en C++ si ses 64 premiers Kio contiennent un marqueur C++ hors commentaires,
directives et chaînes. Le scanner utilise le C dans les autres cas.

## 7. Harnais de bench (WS-D) - sortie `bench/results/<run>.json`

Windows : processus enfant placé dans un **Job Object** (ctypes) → temps CPU user+kernel des descendants
et `PeakProcessMemoryUsed` (pic de mémoire *commit*, nommé honnêtement). Linux/macOS : `getrusage(RUSAGE_CHILDREN)`.
Python lancé via `sys.executable`. Compilation (javac, go build, dotnet build -c Release) HORS mesure.
Alternance bad/good (ABAB) sur ≥ 5 exécutions, médiane + IQR.
```json
{"case":"python/GS101-string-concat","n":10000,
 "bad":{"kernel_ns_med":0,"kernel_ns_iqr":0,"cpu_ms":0,"peak_commit_mb":0},
 "good":{"kernel_ns_med":0,"kernel_ns_iqr":0,"cpu_ms":0,"peak_commit_mb":0},
 "speedup":0,"checksum_equal":true,"energy_j":{"bad":0,"good":0},
 "gco2e":{"fr":0,"eu":0,"world":0},"env":{"os":"…","cpu":"…","runtime":"…"}}
```
