# État de l'art GreenSkill : skills IA, référentiels, linters, mesure, datasets

> Projet GreenSkill, Nuit de l'Info 2026, défi écoconception. Revue faite le 2026-12-03.
> Méthode : recherche web et lecture directe des dépôts GitHub, des docs officielles et des articles arXiv cités. Chaque chiffre a une source. **« à vérifier »** marque une info venue d'une source secondaire, d'une page tronquée ou de mémoire, à confirmer avant de la citer dans le livrable final.
> Convention : « règle » = règle de détection ; « pratique » = bonne pratique d'un référentiel ; « gain » = réduction mesurée (énergie, temps CPU, octets, requêtes).

---

## 0. Synthèse en 15 lignes

1. **Le concurrent direct est `green-claude` (INR)** : 107 règles générales, 137 règles pour 24 langages, plus des hooks Claude Code et un audit déterministe. Mais la détection repose sur des **regex `grep -E` et quelques scripts `awk`, sans AST**. Il n'y a **aucune correction automatique**, **aucune mesure** (le skill refuse explicitement de convertir en joules ou en CO2), **aucun dataset de paires mauvais/bon code avec benchmarks**, et l'évaluation se limite à un test de non-régression des règles. Il ne s'appuie pas non plus sur creedengo ni sur les linters existants (Ruff, ESLint, Roslyn…).
2. **`skill-nr` (INR)** porte les mêmes référentiels vers 11 assistants. Il fournit un fichier piège de 18 défauts plantés : la pré-détection grep en trouve 12/18, un LLM avec les règles 16/18 mais **invente des identifiants RGESN**. Cela justifie une validation des ID de règles côté outil.
3. **CNaught (carbonlog)** fournit `eco-design` et `eco-review`. Ce sont des checklists qualitatives (27 anti-patterns, dont 10 « Code »), **sans scanner ni mesure**. Le plugin `carbonlog` mesure l'empreinte des requêtes LLM, pas celle du code produit.
4. **Le seul travail qui combine skill, analyseur statique, vérificateur et mesure énergétique réelle est académique** : DR. GREENS (SMART-Dal, arXiv 2611.23203, nov. 2026). Il ne couvre que **Python**, avec 12 catégories de smells, 65 causes racines, un analyseur à 40 règles AST + 31 règles Ruff et 258 réparations mesurées. **68,6 % des réparations économisent de l'énergie, avec un gain médian de 24,9 %.** C'est notre meilleure référence méthodologique.
5. **Le repo « Interdato / Ingeniero-Software-Verde-CLAUDE » est introuvable publiquement.** Le compte GitHub `interdato` n'a que 2 dépôts sans rapport.
6. **Le catalogue de règles le plus réutilisable est creedengo (ex-ecoCode)**, avec environ 190 lignes dans `RULES.md`. Son outillage est lourd : plugins SonarQube pour Java, PHP et Python. Deux composants sont légers : `@creedengo/eslint-plugin` (15 règles) et `Creedengo` en NuGet/Roslyn (15 règles C#), et ce sont les seuls directement intégrables.
7. **Les linters à intégrer (wrapper) plutôt que réimplémenter** : Ruff (PERF, FURB, C4, RUF015/017, PLC0207/0208, avec auto-fix), ESLint core et unicorn, Roslyn CA18xx (≈ 75 règles de performance livrées avec le SDK .NET), PMD `category/java/performance` (25 règles), SpotBugs PERFORMANCE (37 patterns), staticcheck SA6xxx, go-critic (13 checkers « performance »), clippy::perf, sqlfluff et sqlcheck, Lighthouse et EcoIndex pour le front. Tous sortent du JSON, et la plupart du SARIF.
8. **Pour la mesure sous Windows** (notre poste de dev), RAPL n'est accessible que via le driver Hubblo (installé par Scaphandre). Alternative : `powercfg /srumutil` (E3, mJ par application). Sous Linux bare-metal, on dispose de RAPL, `perf`, Scaphandre, PowerJoular et CodeCarbon. Dans une VM ou en CI cloud, RAPL est en général indisponible : il faut un **modèle d'estimation** (CCF ou CodeCarbon).
9. **Facteurs carbone retenus** : France 21,7 gCO2e/kWh (RTE 2024, production) ou 51,9 g (ADEME Base Empreinte, mix moyen 2024 en ACV, consommation). UE 213 g (Ember 2024). Monde 473 g (Ember 2024), ou 494 g (valeur par défaut du modèle SWD v4). Transfert réseau : **0,3 kWh/GB** (SWD v4, total) ou **0,001 kWh/GB** (CCF, réseau cloud seul). Il faut documenter le choix, car l'écart atteint un facteur 300.
10. **Les datasets réutilisables comme validation externe** : PIE (C++, 77 967 paires), ECCO (Python, plus de 50 000 paires), EffiBench (1 000 problèmes Python), EffiBench-X (623 problèmes, 6 langages), Mercury (1 889 tâches Python), EvalPerf (118 à 121 tâches), GSO (102 tâches dépôt), SWE-Perf (140 instances) et la taxonomie « energy smells » (21 428 paires Python profilées en énergie, Zenodo). **Aucun ne couvre les anti-patterns web et backend** : N+1, absence de pagination, cache HTTP, compression, polling, sur-fetch d'API, bundle JS. **C'est notre espace de contribution.**

---

## 1. Skills, plugins et règles IA existants pour le « green code »

### 1.1 `Institut-du-Numerique-Responsable/green-claude` (INR) : le concurrent de référence

Source : <https://github.com/Institut-du-Numerique-Responsable/green-claude> (92 étoiles, 0 fork, 179 commits au 2026-12-03 ; code sous Apache-2.0, règles et docs sous CC BY 4.0 ; version du skill 1.6.1).

**Structure du dépôt** (lue directement) :

| Élément | Contenu |
|---|---|
| `skills/green-claude/SKILL.md` | ≈ 15 Ko. Trois modes : Proactif (par défaut), Audit, Browse. Sections « Before you write anything », « Token sobriety », « Recording a decision », « What it does not do ». |
| `skills/green-claude/rules/ecoconception.json` | **107 règles générales** en 9 familles alignées sur le RGESN 2024 (78 critères), plus une catégorie « Hébergement IA ». 38 renvoient à un critère RGESN précis, 67 seulement à une famille, 2 au GSF. ID au format `ECO-<FAMILLE>-NN` (ex. `ECO-ARCH-07`, `ECO-ALGO-08`, `ECO-BACK-01`). |
| `rules/langages/*.json` | **137 règles pour 24 langages** : angular 3, astro 2, c 6, cpp 6, csharp 8, go 6, java 8, javascript 9, julia 3, kotlin 5, nim 3, php 7, python 11, react 3, ruby 7, rust 7, scala 3, shell 6, solid 2, sql 11, svelte 2, swift 15, vue 2, zig 2 (<https://github.com/Institut-du-Numerique-Responsable/green-claude/blob/main/docs/languages/README.md>). |
| `rules/usage.json`, `rules/tokens.json` | 13 pratiques d'usage responsable ; 30 règles de sobriété en tokens `NR-TOK-NNN`, dont 7 obligatoires. |
| `scripts/eco-audit.sh` | ≈ 500 lignes de Bash. Requiert `jq`. Patterns `grep -E` ligne à ligne, détecteurs `awk` (`detect-*.awk`) pour quelques cas multi-lignes, scripts `inspect-*.sh` (poids d'images, de polices). Retire les commentaires avant le matching. **Sortie texte uniquement (ni JSON ni SARIF)**. **Pas d'auto-fix.** Suppressions via `.green-claude/ignore` et `.green-claude/decisions.md`. |
| `scripts/eco-score.sh` | « Densité de patterns pondérée par l'impact ». Le README précise que **cela compte des patterns, pas des joules**. |
| `hooks/` | `PostToolUse` sur `Write\|Edit\|MultiEdit` (audit après écriture), `UserPromptSubmit` (3 questions de cadrage), cache `[cache]` d'une heure, pre-commit (bloquant avec `GREEN_CLAUDE_STRICT=1`), alerte heures creuses (22h-6h UTC). |
| `.github/workflows/eco-audit.yml` | CI : suite de tests des règles et densité affichée dans le résumé du job. |
| `AXES-AMELIORATION.md` | Feuille de route **non implémentée** : (1) déplacer une partie du contrôle en `PreToolUse` avec refus ciblé et **corrections déterministes via `updatedInput`** (ex. `loading="lazy"`, `defer`, import nommé lodash) ; (2) déléguer l'audit à un sous-agent Haiku qui renvoie un rapport à format fixe (`fichier, ligne, ID, impact, remplacement`). |

**Exemple de règles Python** (lu dans `python.json`) : schéma `id, title, description, impact, patterns[], recommendation, example{bad,good}, rgesn_ref, gr491_famille, tags`, avec parfois `detector`. Les 11 règles : ECO-PY-01 N+1 sur queryset (regex `for … in X.objects.(all|filter)(`), 02 queryset non borné, 03 projection des champs (pas de pattern), 04 écritures groupées (pas de pattern), 05 fichier lu en entier, 06 `iterrows`/`axis=1` pandas, 07 concaténation en boucle (détecteur `string_concat_loop`), 08 test d'appartenance sur une grande liste (pas de pattern), 09 cache non borné (`@lru_cache` sans maxsize), 10 `requests.get` sans session, 11 `time.sleep` (polling). **Aucun gain mesuré.** La seule quantification (« un à deux ordres de grandeur » pour pandas) n'a pas de benchmark. **Aucune référence à creedengo.**

**Forces**
- Gros corpus de règles, traçable vers RGESN et GR491, en français, avec une gouvernance (CHANGELOG, CITATION.cff, CONTRIBUTING).
- Bonne intégration Claude Code : plugin, hooks, mode « lean », cache, décisions enregistrées.
- Audit déterministe sans appel au modèle, honnête sur ses limites.
- Prend en compte la sobriété du skill lui-même (tokens).

**Lacunes précises** (ce qui manque pour atteindre l'objectif GreenSkill)

| # | Lacune | Preuve |
|---|---|---|
| G1 | **Détection lexicale (regex), pas syntaxique.** Faux positifs : `time.sleep` est signalé partout, `.objects.all()` même s'il est paginé plus loin. Faux négatifs : N+1 via une relation ORM (`book.author.name` dans une boucle), boucles multi-lignes. | `eco-audit.sh` : `grep -E` ligne à ligne plus quelques `awk`. |
| G2 | **Pas de correction automatique.** Il affiche des exemples `bad/good` mais ne modifie pas le code. Les corrections déterministes ne sont qu'une proposition dans `AXES-AMELIORATION.md`. | README et AXES. |
| G3 | **Aucune mesure ni estimation** énergie/CO2 du code analysé. Le score ne compte que des patterns. | SKILL.md : refuse de convertir en W, J ou CO2. |
| G4 | **Pas de dataset de paires mauvais/bon code avec benchmarks**, donc aucune preuve que les règles font gagner quoi que ce soit. | README : « no separate dataset ». |
| G5 | **Évaluation limitée** : tests unitaires des regex en CI. Pas de précision ni de rappel sur un corpus réel, pas d'évaluation du skill (déclenchement, qualité des corrections, préservation du comportement). | CI eco-audit.yml. |
| G6 | **Ne réutilise pas l'écosystème** : ni creedengo, ni Ruff/ESLint/Roslyn/PMD, qui ont déjà des centaines de règles de performance testées et souvent auto-fixables. | Aucune mention. |
| G7 | **Sorties non standard** : texte seulement, pas de SARIF ni de JSON, donc pas d'intégration GitHub Code Scanning ou IDE. | `eco-audit.sh`. |
| G8 | **Faible profondeur par langage** pour nos cibles : JS 9 règles, Java 8, C# 8, Go 6, PHP 7, contre 15 rien que pour Swift. | docs/languages. |
| G9 | **Pas de priorisation par impact quantifié** (seulement Élevé/Moyen/Faible). Pas de notion de « point chaud » (code exécuté par requête ou en boucle, contre code exécuté une fois). | Schéma JSON. |
| G10 | Déclenchement non garanti : le README le reconnaît et recommande une ligne dans `CLAUDE.md`. Notre déclencheur explicite (« réduis la consommation de… », `/greenskill-analyser`) est un plus. | README. |

### 1.2 `Institut-du-Numerique-Responsable/skill-nr` (INR)

Source : <https://github.com/Institut-du-Numerique-Responsable/skill-nr>, fiche ISIT <https://sustainableit-tools.isit-europe.org/en/tools/skill-nr.html>.

- **Objet** : règles d'écoconception et d'accessibilité (RGESN, GR491, Opquast, RGAA) générées pour **11 assistants** : Continue (source), Claude Code, Cursor, GitHub Copilot, Gemini CLI, OpenCode, Mistral Vibe, Kilo Code, Codex, Kimi CLI, ChatGPT. Couvre **13 langages** (SQL/PL-SQL, HTML, CSS, JS, TS, Java, C#, Python, PHP, Ruby, Rust, C, C++).
- **Outillage** : `scripts/eco-audit.sh` (pré-filtre grep, hook git), `masquer-commentaires.py`, `generer-versions.py` (un format par assistant), `scorer-detection.py`.
- **Évaluation (le point le plus intéressant)** : `verification/` contient un HTML et un SQL avec **18 défauts plantés**. Le grep en trouve **12/18**. Un modèle local avec les règles chargées en trouve **16/18**, mais **cite un critère RGESN inexistant et invente des titres**. D'où un contrôle de chaque identifiant contre `referentiels/`. Sur 600 fichiers d'un projet open source, l'audit a donné 3 constats bloquants, tous valides.
- **Lacunes** : mêmes limites que green-claude (regex, pas de fix, pas de mesure). Le corpus d'évaluation est minuscule (2 fichiers).
- **Utile pour nous** : (a) le format multi-assistants (Cursor `.mdc`, `copilot-instructions.md`, `AGENTS.md`) peut être généré à partir de notre base ; (b) l'idée du « scorer » qui vérifie les ID cités par le LLM est à reprendre telle quelle.

### 1.3 CNaught : `carbonlog`, `eco-design`, `eco-review`

Sources : <https://github.com/CNaught-Inc/claude-code-plugins/tree/main/plugins/carbonlog>, SKILL eco-review <https://claudskills.com/skills/eco-review/SKILL.md>, presse <https://www.opensourceforu.com/2026/03/cnaught-open-sources-plugin-to-measure-ai-energy-and-carbon-use/>.

| Composant | Ce qu'il fait | Forces | Lacunes |
|---|---|---|---|
| `carbonlog` (plugin) | Estime l'énergie et le CO2 **des requêtes Claude** : `E(Wh) = (TTFT + tokens_out/TPS) × (P_GPU×u + P_nonGPU×u) × PUE`, `CO2 = E × CIF`. Hook `Stop`, SQLite local `~/.claude/carbonlog.db`, commandes `/carbonlog:report`… | Méthodologie publiée (`methodology.md`), statusline. | Mesure **l'IA, pas le code produit**. Valeurs numériques des facteurs non publiées sur la page. |
| `eco-review` (skill) | Audit `/eco-review` contre **27 anti-patterns** : Infra I1-I7 (région carbonée, images de conteneur, compute toujours allumé, cache CI, sur-provisionnement, CI redondante, x86 vs ARM), **Code C1-C10** (polling, texte non compressé, Cache-Control absent, images non optimisées, gros bundles, sérialisation verbeuse, code mort front, scripts tiers, polices non subsettées, vidéo), Produit P1-P4, Archi A1-A6 (synchrone non urgent, pas de CDN, jobs monolithiques, données redondantes, **N+1**, logs verbeux). Rapport trié par impact/effort (Quick win / Next sprint / Roadmap). `.eco-ignore`. | Bonne présentation orientée décision (TL;DR top 3, co-bénéfices séparés), table d'intensité carbone par région cloud (`data/carbon-intensity.md`). | **Pas de scanner** : c'est le LLM qui lit le code. Pas d'ID de ligne fiable, pas de fix, pas de mesure, macro-patterns seulement. |
| `eco-design` (skill) | Checklist « eco-first » en phase de conception (infra, code/API, produit, archi). Exige une ligne « Sustainability impact » propre au projet et des risques techniques et d'usage. | Bon cadrage du ton (accepte le refus du développeur, « Product trade-off »). | Purement qualitatif. |

### 1.4 « Interdato / Ingeniero-Software-Verde-CLAUDE »

**Introuvable publiquement au 2026-12-03.** La recherche GitHub `Ingeniero-Software-Verde` donne 0 résultat. Le compte `github.com/interdato` n'expose que `solucionesdigitales` et `Deteccion-CamarasIA`, et aucune recherche web ne relie « Interdato » à un CLAUDE.md « software verde ». Hypothèses : dépôt privé, supprimé ou renommé. **À demander au jury ou à l'organisateur s'il est cité dans le sujet.** On ne peut rien en dire de factuel.

### 1.5 Autres skills et outils « green » pour assistants

| Projet | Source | Ce qu'il fait | Mesure / scanner | Limites |
|---|---|---|---|---|
| **fullo/sustainable-code-skill-setup** « Green Coding Skills » v3.2 (Daruma Consulting, MIT) | <https://fullo.github.io/sustainable-code-skill-setup/> | 8 skills (`/gc-setup` audit en 9 phases, `/gc-dev`, `/gc-measure-sci`, `/gc-estimate-emissions`, `/gc-mobile-ios`, `/gc-mobile-android`, `/gc-verify`…), plus un serveur MCP à 8 outils : `sci_calculate`, `grid_carbon_intensity`, `swd_estimate`, `swd_batch`, `check_green_hosting`, `wsg_compliance_score`, **`creedengo_check`**, `sci_compare`. | SCI et SWD v4 (estimations par page), Lighthouse CI. « Chain-of-Verification » sur les rapports. | **Le plus proche de notre ambition côté mesure** (SCI, SWD). Mais pas de dataset ni de benchmark, et pas de correction automatique documentée. Le nombre de règles creedengo réellement exécutées n'est pas précisé. |
| **melodic-software / green-software** (MIT, 5 étoiles) | <https://mcpmarket.com/tools/skills/green-software-assessment-optimization> | Guidance GSF et SCI : points chauds carbone, région cloud, demand shifting, lazy evaluation, batching. | Formule SCI, sans outillage. | Générique, aucune règle de code. |
| **aws-samples / sustainability-optimization** | <https://www.skills.sh/aws-samples/sample-well-architected-skills-and-steering/sustainability-optimization> | Revue de charge de travail selon le pilier Durabilité AWS. | Non. | Niveau architecture cloud. |
| **Cure-Consulting / green-software** | <https://skills.rest/skill/green-software> | Carbon-aware computing, reporting. | Non (à vérifier). | Générique. |
| **EcoCompute** | <https://clawhub.ai/skills/ecocompute> | Énergie de l'inférence LLM. | Non. | Hors périmètre code applicatif. |
| **claude-carbon** (MIT) | <https://sustainableit-tools.isit-europe.org/en/tools/claude-carbon.html> | Empreinte d'une session Claude Code dans la statusline. | Estimation des tokens. | Hors périmètre. |
| **eslint-plugin-green** 1.0.0-alpha.1 | <https://app.unpkg.com/eslint-plugin-green@1.0.0-alpha.1/files/README.md> | Quelques règles : boucles inefficaces, `addEventListener` sans `removeEventListener`. | - | Alpha, confidentiel. |
| **Cursor rules / Copilot instructions** | Recherche web | **Aucun jeu de règles « green code » notable** trouvé sur awesome-cursorrules ou équivalent. Le seul générateur sérieux est `skill-nr` (§1.2). | - | Lacune : notre base pourra **générer** `.cursor/rules/*.mdc`, `.github/copilot-instructions.md` et `AGENTS.md` (petit plus pour le jury). |

### 1.6 Travaux de recherche sur les skills d'agent pour l'efficacité

| Travail | Source | Contenu clé | Pertinence |
|---|---|---|---|
| **DR. GREENS** (Mehditabar, Rajput, Sharma, nov. 2026) | <https://arxiv.org/abs/2611.23203>, réplication <https://github.com/SMART-Dal/Energy-Smell-Detection-with-Agents-Skills> | Skill d'agent pour **Python** : taxonomie de 12 smells et 65 causes racines ; guidance de réparation tirée de **230 cas mesurés** ; analyseur statique de **40 règles AST + 31 règles Ruff** couvrant 49 des 65 causes, validé sur 515 cas de test dont 319 négatifs ; **vérificateur indépendant** (génère des entrées limites et 4 entrées de forte charge, compare retour, état des arguments, sorties et fichiers). Mesure : profileur CodeGreen, protocole apparié (≈ 3 s de travail, 9 paires par entrée, IC 95 % excluant 0 et supérieur au bruit). Évalué sur 3 dépôts (vespa sample-apps, dx-toolkit, otel community) avec Claude Sonnet et Haiku. **258 réparations mesurées : 68,6 % économisent de l'énergie, gain médian 24,9 %.** Le skill avec taxonomie bat la ligne de base sans taxonomie sur les 3 dépôts. | **Modèle méthodologique à suivre** : taxonomie + analyseur + vérificateur + mesure appariée. Il est mono-langage et ne cible pas le web/backend : notre différenciation est la couverture multi-langage et les anti-patterns I/O, DB et réseau. |
| **Taxonomie « energy smells »** (mêmes auteurs, avr. 2026) | <https://arxiv.org/html/2604.04809v1>, données <https://doi.org/10.5281/zenodo.18896365> | 12 catégories (C1 calcul redondant, C2 surcoût d'appel, C3 itération inefficace, C4 flot de contrôle, C5 structure de données, C6 mémoire, C7 algorithme, C8 absence de réutilisation, **C9 accès externe (DB, FS, API)**, C10 primitives sous-utilisées, C11 concurrence, C12 localité matérielle). Fondée sur **21 428 paires Python** (Pie-Perf/CodeNet) profilées en énergie avec `perf`. Les 3 000 paires de plus grand écart sont classées par LLM. Gains médians : C5 3 989 J, C6 3 670 J, C7 1 119 J. | Taxonomie réutilisable comme **axe de classement** de notre base de règles. |
| **EffiSkill** (mars 2026) | <https://arxiv.org/abs/2603.27850> | Mine des « skills » d'optimisation à partir de paires lent/rapide, puis les applique sans exécution. Gain de +3,69 à +12,52 points de taux de succès d'optimisation sur EffiBench-X. | Montre qu'une bibliothèque de transformations nommées aide le LLM. Cela valide l'idée d'une base de règles avec exemples `bad/good`. |
| **Green Code or Costly Code?** (Emami et al., ICSE 2027) | <https://arxiv.org/abs/2610.32891> | 11 modèles sur les 1 000 problèmes EffiBench. **38 configurations sur 44 produisent du code plus énergivore que la référence humaine (+6 % à +638 %).** L'inférence coûte entre 0,47 et 6,50 MJ. Le point d'équilibre médian est d'environ **200 000 exécutions par problème**. Limiter les tokens de sortie réduit l'énergie d'inférence de 72 %. | **Argument fort** : l'optimisation « à l'aveugle » par LLM peut coûter plus qu'elle ne rapporte. Il faut cibler les points chauds, des règles déterministes et une sortie concise. |

### 1.7 Analyse d'écart : ce qu'un skill plus solide doit apporter

| Capacité | green-claude | skill-nr | CNaught | fullo GCS | DR. GREENS | **GreenSkill (cible)** |
|---|---|---|---|---|---|---|
| Langages web/backend (JS/TS, Py, Java, C#, PHP, Go, SQL) | ✅ (règles minces) | ✅ | ~ (macro) | ~ | ❌ (Python seul) | ✅ profondeur ≥ 10 règles par langage |
| Détection syntaxique (AST / tree-sitter) | ❌ regex | ❌ regex | ❌ LLM | ~ (via creedengo) | ✅ | ✅ (ast-grep/Semgrep plus linters natifs) |
| Intégration des linters existants (Ruff, ESLint, Roslyn…) | ❌ | ❌ | ❌ | ~ creedengo | ✅ Ruff | ✅ orchestrateur multi-linters |
| Correction automatique sûre | ❌ | ❌ | ❌ | ❌ | ✅ (agent + vérif) | ✅ fixes déterministes, plus LLM guidé par règle avec diff |
| Vérification que le fix préserve le comportement | ❌ | ❌ | ❌ | ~ CoVe sur rapports | ✅ | ✅ tests existants + tests différentiels générés |
| Mesure / estimation énergie et CO2 du code | ❌ (refusé) | ❌ | ❌ (mesure le LLM) | ✅ SCI/SWD (page) | ✅ CodeGreen | ✅ mesure (RAPL/E3) plus modèle d'estimation documenté |
| Dataset de paires mauvais/bon mesurées | ❌ | ❌ (18 pièges) | ❌ | ❌ | ✅ 230 cas (Python) | ✅ paires multi-langages avec benchmarks |
| Harnais d'évaluation (précision, rappel, gains, déclenchement) | ~ (tests regex) | ~ (scorer 18) | ❌ | ~ | ✅ | ✅ |
| Sortie SARIF / JSON | ❌ | ❌ | ❌ | ? | ? | ✅ |
| Priorisation par impact quantifié et « hotness » | ❌ (H/M/L) | ❌ | ~ (effort) | ~ | ✅ | ✅ score = gain estimé × fréquence d'exécution |
| Traçabilité RGESN / RWEB / creedengo / GSF | RGESN, GR491 | RGESN, GR491, Opquast | sources citées | WSG, GSF | taxonomie | ✅ multi-référentiels plus ID vérifiés |
| Sobriété du skill (tokens, sous-agent) | ✅ | ~ | ~ | ? | ? | ✅ scanner déterministe d'abord, LLM sur les constats seulement |

**À retenir pour le pitch** : GreenSkill est le premier skill multi-langages qui **détecte par AST et par les linters natifs**, **corrige** avec vérification, **chiffre** les gains (mesure, ou estimation documentée et sourcée) et **prouve** son efficacité sur un dataset de paires mesurées et un harnais d'évaluation.

---

## 2. Catalogues de règles et référentiels

### 2.1 creedengo (ex-ecoCode, Green Code Initiative)

Sources : matrice `RULES.md` <https://github.com/green-code-initiative/creedengo-rules-specifications/blob/main/RULES.md> (≈ 190 lignes), plugins par langage sous <https://github.com/green-code-initiative>.

**Distribution** (déterminante pour l'intégration) :

| Langage | Composant | Distribution | Exécutable hors SonarQube ? |
|---|---|---|---|
| Java | `creedengo-java` | Plugin SonarQube (jar), compatible SQ 9.4 à 26.11, Java 11/17/21 | ❌ (SonarQube nécessaire, image Docker fournie) |
| Python | `creedengo-python` | Plugin SonarQube, image `ghcr.io/green-code-initiative/sonarqube-creedengo-python` | ❌ |
| PHP | `creedengo-php` | Plugin SonarQube | ❌ |
| JS/TS | `@creedengo/eslint-plugin` (npm), ESLint 9/10 | Plugin ESLint, config `creedengo.configs.recommended` | ✅ **léger** |
| C# | `Creedengo` (NuGet, analyseurs Roslyn) plus `Creedengo.Tool` (CLI `creedengo-cli analyze x.sln report.json`) | NuGet / outil dotnet | ✅ **léger** |
| Android / iOS | `creedengo-android`, `creedengo-ios` | Plugins SonarQube | ❌ (hors périmètre) |

**Matrice des règles par langage** (✅ implémentée, 🚧 en cours, 🚀 à implémenter ; seules les lignes avec au moins un ✅ ou 🚧 dans nos langages sont gardées, plus les règles mobiles groupées) :

| ID | Règle | Java | PHP | JS/TS | Python | C# |
|---|---|---|---|---|---|---|
| GCI1 | Appel d'un repository Spring dans une boucle ou un stream | ✅ | | | | |
| GCI2 | Multiples if-else (préférer switch) | ✅ | ✅ | 🚀 | déprécié | 🚀 |
| GCI3 | Taille de collection recalculée dans la condition de boucle | ✅ | ✅ | 🚀 | | |
| GCI4 | Variables globales | | ✅ | 🚀 | ✅ | |
| GCI5 | `PreparedStatement` plutôt que `Statement` | ✅ | | | | |
| GCI7 | Réécriture de getters/setters natifs | | | 🚀 | ✅ | |
| GCI9 | Import de toute une librairie | | | ✅ | | |
| GCI10 | Images vectorielles non optimisées | 🚀 | 🚀 | 🚀 | ✅ | |
| GCI11 | Accès multiples au même élément DOM | | | ✅ | | |
| GCI12 | Changements de style multiples non groupés | | | ✅ | | |
| GCI13 | Collections d'API sans pagination | | | ✅ | | |
| GCI24 | Résultats SQL non limités | 🚧 | 🚀 | ✅ | ✅ | 🚀 |
| GCI25 | Image avec `src` vide | | | ✅ | | |
| GCI26 | Notations CSS abrégées | | | ✅ | | |
| GCI27 | `System.arraycopy` pour copier des tableaux | ✅ | | | | |
| GCI28 | Exceptions de lecture de fichier (FileNotFound) | ✅ | | | | |
| GCI29 | Animations CSS | | | ✅ | | |
| GCI30 | Feuille de style d'impression | | | ✅ | | |
| GCI31 | Formats d'image plus légers | 🚧 | | ✅ | | |
| GCI32 | Builder/buffer initialisé à la bonne taille | ✅ | | | | |
| GCI35 | try/catch sur fichier inexistant (vérifier avant) | | ✅ | 🚀 | ✅ | |
| GCI36 | Autoplay audio/vidéo | | | ✅ | | |
| GCI67 | `$i++` plutôt que `++$i` | | ✅ | 🚀 | | |
| GCI69 | Fonction invariante appelée dans la condition de boucle | ✅ | ✅ | 🚀 | | ✅ |
| **GCI72** | **Requête SQL dans une boucle** | ✅ | ✅ | 🚀 | ✅ | ✅ |
| **GCI74** | **`SELECT *`** | ✅ | ✅ | 🚀 | ✅ | 🚀 |
| GCI75 | Concaténation de chaînes en boucle | refusé | | | | ✅ |
| GCI76 | Collections statiques | ✅ | | | | |
| GCI77 | `Pattern.compile()` hors contexte statique | ✅ | | | | |
| GCI78 | Paramètre constant dans un batch update | ✅ | | | | |
| GCI79 | Libérer les ressources (try-with-resources) | ✅ | | | | |
| GCI81 | Spécifier le layout des structs | | | | | ✅ |
| GCI82 | Rendre la variable constante | refusé | 🚀 | 🚀 | | ✅ |
| GCI83 | `nameof` plutôt qu'`Enum.ToString()` | | | | | ✅ |
| GCI84 | Éviter `async void` | | | | | ✅ |
| GCI85 | Rendre le type `sealed` | | | | | ✅ |
| GCI86 | Pas de `GC.Collect` | | | | | ✅ |
| GCI87 | Utiliser l'indexeur de collection | | | | | ✅ |
| GCI88 | Dispose asynchrone | | | | | ✅ |
| GCI89 | Cache de fonction sans limite (`lru_cache`) | | | | ✅ | |
| GCI90 | `Cast` plutôt que `Select` pour caster | | | | | ✅ |
| GCI91 | Filtrer avant de trier (`Where` avant `OrderBy`) | 🚧 | | | 🚀 | ✅ |
| GCI92 | `string.Length` plutôt que comparaison à "" | | | | | ✅ |
| GCI93 | Retourner directement la `Task` | | | | | ✅ |
| GCI94 | `orElseGet` plutôt que `orElse` | ✅ | | | | |
| GCI95 | `RULES.md` : « éviter les colonnes SQL non utilisées » (Java 🚧). **Mais `creedengo-csharp` utilise GCI95 pour « `is` plutôt que `as` »** | 🚧 | | | | ✅* |
| GCI96 | pandas : ne lire que les colonnes nécessaires du CSV | | | | ✅ | |
| GCI97 | Calcul du carré optimisé (`x*x` vs `x**2`) | | | | ✅ | |
| GCI98 | Exceptions runtime évitables par un test | 🚧 | | | | |
| GCI99 | Éviter le format CSV (données) | 🚀 | 🚀 | 🚀 | ✅ | 🚀 |
| GCI100-102, 104 | IA PyTorch : `no_grad`, biais avant batchnorm, pinned memory, tenseurs créés directement | | | | ✅ | |
| GCI103 | `.items()` alors que seules les clés ou valeurs servent | | | | ✅ | |
| GCI105 | Concaténation de chaînes Python | | | | ✅ | |
| GCI106 | `sqrt` dans une boucle | | | | ✅ | |
| GCI107 | Opérations matricielles itératives (vectoriser) | | | | ✅ | |
| GCI108 | `appendleft` (deque) plutôt que `insert(0)` | | | | ✅ | |
| GCI109 | Exceptions comme flot de contrôle | | | | ✅ | |
| GCI110 | Imports wildcard | | | | ✅ | |
| GCI111 | Interpolation dans les appels de logging | | | | ✅ | |
| GCI112 | Empreinte mémoire des dataclasses (`slots=True`) | | | | ✅ | |
| GCI114 / 115 | `range(len())` ; list comprehension plutôt que boucle | | | | 🚀 | |
| GCI203 | Formats de fichiers non optimisés | 🚧 | 🚀 | 🚀 | ✅ | 🚀 |
| GCI404 | List comprehension dans une itération (préférer un générateur) | | | | ✅ | |
| GCI535 | `Intl.NumberFormat` natif plutôt qu'une librairie | | | 🚧 | | |
| GCI536 | Polling sans vérifier la visibilité de la page | | | 🚀 | | |
| CRJVM206 | **N+1 selects** | 🚧 | ❓ | ❓ | ❓ | ❓ |
| CRJVM207 | Données client sans fin de vie | 🚧 | | | | |
| GCI500-549 | **Android** (≈ 45 règles : wake lock, GPS, BLE, capteurs, mode sombre…) et **iOS** (GCI505, 509, 513-516, 519, 520, 522, 524, 530, 533, 534, 603) | - | - | - | - | - |

\* Incohérence d'ID entre la spec et l'implémentation C# : **à vérifier** avant toute référence croisée. Règles du plugin ESLint (15) : `avoid-autoplay`, `avoid-brightness-override`, `avoid-css-animations`, `avoid-high-accuracy-geolocation`, `avoid-keep-awake`, `limit-db-query-results`, `no-empty-image-src-attribute`, `no-import-all-from-library`, `no-imported-number-format-library`, `no-multiple-access-dom-element`, `no-multiple-style-changes`, `no-torch`, `prefer-collections-with-pagination`, `prefer-lighter-formats-for-image-files`, `prefer-shorthand-css-notations`, `provide-print-css`. Règles refusées ou supprimées (utile pour éviter des règles « mythes ») : GCI8 (JS), GCI34 (Python, PHP), GCI63, GCI66 (simple vs double quote, toutes langues), GCI69 (Python), GCI75 et GCI82 (Java), GCI4 (Java), GCI67 (Java, déprécié).

**Points clés** : (1) creedengo a éliminé plusieurs « micro-optimisations mythiques » **après mesure** (quotes, `$i++`…), et notre base doit les exclure explicitement ; (2) la couverture backend web reste mince (N+1 seulement 🚧 en Java, rien pour Go). (3) Licence des plugins : GPL-3.0 (**à vérifier** pour chaque dépôt). On réutilise les **ID et la logique**, pas le code.

### 2.2 « 115 bonnes pratiques d'écoconception web » : RWEB (CNUMR / GreenIT.fr, F. Bordage)

Sources : <https://github.com/cnumr/best-practices> (492 étoiles), fiches <https://rweb.greenit.fr/fr/fiches>. La 4e édition du livre date de mai 2022 et la 5e (Eyrolles) du 26/06/2025. Le site compte **119 fiches `RWEB_0001`-`RWEB_0119`**, rattachées au RGESN depuis la v5. Licence : « sources et contenus protégés », voir `LICENCE.md` (**à vérifier** : probablement non commerciale et sans modification). **On cite les ID, on ne copie pas le texte.**

Fiches directement liées au **code** (cibles de détection ou de correction) :

| Domaine | Fiches RWEB |
|---|---|
| Backend / données | **0016** Cache des données calculées souvent utilisées · **0017** Éviter le transfert de gros volumes depuis le SGBD · **0021** Limiter les appels aux API HTTP · **0023** Réduire le volume de données stockées · **0024** Limiter les connexions à la BDD · **0025** Request collapsing · **0026** Circuit breaker · **0063** Format de données adapté pour la BDD · **0065** Regrouper les requêtes BDD · **0066** Optimiser les requêtes BDD · **0079** Politique d'expiration et suppression des données · **0086** Serveur asynchrone · **0087** Réduire les logs serveur · **0088** Supprimer warnings et notices · **0007** Traitement asynchrone · **0029** Version récente du langage et de la plateforme |
| HTTP / cache / transfert | **0047** Limiter le nombre de requêtes HTTP · **0062** Taille des cookies · **0070** CDN · **0071** Niveaux de cache du serveur d'application · **0072** Mettre en cache les réponses AJAX · **0073** Caches en RAM · **0074** Cache HTTP · **0075** En-têtes Expires/Cache-Control · **0076** Compresser CSS, JS, HTML, SVG · **0077** Minifier · **0078** Combiner CSS/JS · **0081** Domaine sans cookie · **0082** Limiter les domaines · **0083** HTTP/2 · **0112** Éviter les redirections · **0018** Pages statiques · **0020** Pages d'erreur statiques |
| JavaScript / DOM | **0015** N'utiliser que les portions indispensables des bibliothèques · **0034** Rechargement partiel · **0044** Limiter les modifications du DOM en le traversant · **0045** Rendre invisibles les éléments modifiés · **0046** Ne charger données ou code que si indispensable · **0052** Réduire repaint/reflow · **0053** Éviter les traitements JS bloquants · **0054** Mettre en cache les objets souvent accédés · **0056** Délégation d'événements · **0057** Réduire les accès au DOM · **0060** Service Workers · **0064** Stocker localement les données statiques · **0009** Éviter les animations JS/CSS · **0013** Pagination plutôt que défilement infini · **0014** Saisie assistée plutôt qu'autocomplétion |
| Médias / CSS | **0048** Dimensionner les images côté navigateur · **0049** Optimiser les images · **0051** Lazy loading · **0099** Limiter les GIF animés · **0100** Optimiser le SVG · **0106** Pas d'autoplay · **0032** Polices standards · **0035/0036** Limiter et découper les CSS · **0041** Sélecteurs CSS efficaces · **0118/0119** Notation abrégée et regroupement CSS |

### 2.3 RGESN 2024 (ARCEP / ARCOM / DINUM / ADEME / CNIL / Inria)

Source : <https://ecoresponsable.numerique.gouv.fr/publications/referentiel-general-ecoconception/> ; PDF <https://ecoresponsable.numerique.gouv.fr/docs/2024/rgesn-mai2024/referentiel_general_ecoconception_des_services_numeriques_version_2024.pdf>. **78 critères en 9 thématiques** : 1 Stratégie, 2 Spécifications, 3 Architecture, 4 UX/UI, 5 Contenus, 6 Frontend, 7 Backend, 8 Hébergement, 9 Algorithmie. Critères **pertinents pour du code** (titres résumés) :

| Critère | Résumé | Détectable dans le code ? |
|---|---|---|
| 3.1 | Architecture conçue pour limiter son impact | Partiel (dépendances, services) |
| 3.2 | Ressources adaptées à la charge réelle (scalabilité) | Config infra (k8s, serverless) |
| 3.6 | Mises à jour incrémentales | Non |
| 3.7 | Environnements de dev, préprod et test dimensionnés au besoin | Config CI/IaC |
| 4.1 | Lecture automatique désactivée (animations, vidéos, sons) | ✅ `autoplay` |
| 4.2 | Pas de défilement infini | ✅ heuristique (IntersectionObserver + fetch page suivante) |
| 4.8 | Limiter les polices téléchargées | ✅ CSS `@font-face` et liens Google Fonts |
| 4.9 | Limiter les requêtes client-serveur pendant la saisie | ✅ `oninput` + fetch sans debounce |
| 4.10 | Valider les formulaires sans appel serveur | ✅ partiel |
| 4.13 | Limiter les notifications | Partiel |
| 5.1 / 5.2 | Format et compression d'image adaptés | ✅ fichiers et `<img>` |
| 5.3 / 5.4 | Résolution et codec vidéo adaptés | Partiel |
| 6.1 | Poids maximal et nombre de requêtes par écran | ✅ via Lighthouse/EcoIndex |
| **6.2** | **Cache côté client** | ✅ en-têtes HTTP, config serveur |
| **6.3** | **Compression des ressources transférées** | ✅ middleware gzip/brotli |
| 6.4 | Images proches de leur taille d'affichage | ✅ `srcset`, dimensions |
| **6.5** | **Ne charger que les ressources utilisées** | ✅ imports, lazy loading, code splitting |
| 6.6 | Limiter l'usage des capteurs | ✅ géolocalisation haute précision |
| 6.7 | Ressources statiques sur un domaine unique en HTTP/2 ou 3 | Partiel |
| **7.1** | **Cache serveur des données les plus utilisées** | ✅ heuristique (requêtes répétées sans cache) |
| **7.2** | **Durées de conservation des données, puis suppression ou archivage** | ✅ partiel (TTL, purge) |
| 7.3 | Informer des traitements en arrière-plan | Non |
| 8.8 / 8.9 / 8.10 | Données chaudes et froides, duplication, ordonnancement hors pic | Config |
| 9.1-9.7 | IA : besoin d'entraînement, méthode la plus simple, données minimales, fréquence de réentraînement, compression, stratégie d'inférence | Partiel (code ML) |

### 2.4 GR491 (INR)

Source : <https://gr491.isit-europe.org/>. Guide de référence de conception responsable de services numériques : **61 recommandations, 516 critères**, en **8 familles** (Stratégie, Spécifications, UX/UI, Contenus, Front-end, Architecture, Back-end, Hébergement). Licence ouverte Etalab v2.0, donc **réutilisable avec attribution** (contrairement au RWEB). Vues par ODD et par « Incontournables ». Le format des identifiants n'est pas documenté sur la page d'accueil (**à vérifier** avant de citer des critères précis). green-claude rattache ses règles aux familles GR491 (champ `gr491_famille`).

### 2.5 Green Software Foundation : SCI et catalogue de patterns

- **SCI, ISO/IEC 21031:2024** (mars 2024, issue de la spec Linux Foundation SCI v1.0) : <https://www.iso.org/standard/86612.html>, spec ouverte <https://sci.greensoftware.foundation/>. **SCI = ((E × I) + M) par R** : E = énergie (kWh), I = intensité carbone **marginale et localisée** (gCO2e/kWh), M = émissions intrinsèques allouées (matériel), R = unité fonctionnelle (requête API, utilisateur, job…). C'est un **taux** et non un total ; les compensations sont exclues. → **Notre rapport doit exprimer les gains en SCI par requête** (ex. gCO2e pour 1 000 requêtes).
- **Green Software Patterns** : <https://patterns.greensoftware.foundation/>. Par cycle de vie : Requirements 3, Architecture 11, Design 1, **Development 25**, Operations 13. Par persona : Front End 15, DevOps 31, Software Eng. 11, AI/ML 11, Solution Architect 16. Les **25 patterns « Development »** : Avoid an excessive DOM size · Avoid chaining critical requests · Avoid tracking unnecessary data · **Cache static data** · Compress stored data · **Compress transmitted data** · Defer offscreen images · Deprecate GIFs for animated content · **Enable text compression** · **Keep request counts low** · Leverage pre-trained models · Minimize main thread work · Minimize deployed environments · Optimize agent orchestration to reduce unnecessary model calls · Optimize data storage formats for AI · Optimize image size · **Reduce transmitted data** · Remove unused CSS definitions · Select efficient ML frameworks · Serve images in modern formats · Terminate TLS at border gateway · **Use asynchronous network calls instead of synchronous** · Use compiled languages · Use right-sized AI models · Use server-side rendering for high-traffic pages.

### 2.6 W3C Web Sustainability Guidelines (WSG)

<https://www.w3.org/TR/web-sustainability-guidelines/> : Group Note Draft du **Sustainable Web Interest Group** (rattaché au W3C depuis oct. 2024), en 4 catégories (UX Design, Web Development, Hosting & Infrastructure, Business Strategy), avec un document compagnon d'**Impact Ratings** (high/medium/low/indeterminate) : <https://www.w3.org/TR/wsg-ir/>. Environ 80 guidelines selon fullo GCS (**à vérifier** sur la version courante). Utile pour le **mapping international** de nos règles front.

### 2.7 Piliers « durabilité » des clouds

| Cloud | Source | Éléments pertinents pour le code |
|---|---|---|
| **AWS** Well-Architected, Sustainability Pillar | <https://docs.aws.amazon.com/wellarchitected/latest/sustainability-pillar/software-and-architecture.html> | **SUS03 Software & architecture** : BP01 jobs asynchrones et planifiés · BP02 retirer les composants peu utilisés · **BP03 optimiser les zones de code qui consomment le plus de temps ou de ressources** · BP04 réduire l'impact sur les terminaux · BP05 patterns adaptés aux accès et au stockage des données. **SUS04 Data** (titres **à vérifier**) : classification, technologies adaptées aux accès, rétention, suppression des données redondantes, stockage partagé, sauvegardes minimales, cycle de vie entre tiers de stockage, minimiser les mouvements de données. |
| **Google Cloud** Architecture Framework, pilier durabilité | <https://docs.cloud.google.com/architecture/framework/sustainability/energy-efficient-software> | Logiciel économe en énergie : utilisation CPU, temps d'inactivité, cache backend (un taux de hit élevé réduit l'énergie par requête de façon quasi linéaire), algorithmes efficaces. |
| **Azure** Well-Architected « Sustainable workloads » | <https://learn.microsoft.com/azure/well-architected/sustainability/> (**à vérifier**) | Conception applicative : async, scale-to-zero, cache, CDN, choix de région. |

---

## 3. Linters existants à intégrer plutôt qu'à réimplémenter

Principe : notre scanner est un **orchestrateur**. Il lance les linters natifs avec une **sélection de règles « green »**, normalise en SARIF/JSON, mappe chaque règle native vers notre ID `GS-xxx` (avec renvoi creedengo/RWEB/RGESN), puis complète avec nos **règles maison** (ast-grep ou Semgrep) pour les anti-patterns que personne ne couvre (N+1 ORM, fetch en boucle, absence de pagination, polling, cache HTTP absent…).

### 3.1 Python : Ruff (MIT, binaire Rust, `pip install ruff` / `uv tool install ruff`)

Source : <https://docs.astral.sh/ruff/rules/>. Invocation : `ruff check --select PERF,FURB,C4,RUF015,RUF017,PLC0207,PLC0208,PLR1714,PLC0206,PLR1733,PLR1736,PLW3301,SIM110,UP --output-format json|sarif [--fix --unsafe-fixes] .`

| Groupe | Règles (fix ✔ = auto-fix disponible) |
|---|---|
| **Perflint (PERF)** | PERF101 unnecessary-list-cast ✔ · PERF102 incorrect-dict-iterator ✔ · **PERF203 try-except-in-loop** · **PERF401 manual-list-comprehension** ✔ · PERF402 manual-list-copy · PERF403 manual-dict-comprehension ✔ |
| **Ruff « performance »** | **RUF015** unnecessary-iterable-allocation-for-first-element · **RUF017 quadratic-list-summation** (`sum(lists, [])`) · RUF005 collection-literal-concatenation |
| **Pylint (PL)** | PLC0207 missing-maxsplit-arg · PLC0208 iteration-over-set · PLR1714 repeated-equality-comparison · PLC0206 dict-index-missing-items · PLR1733 / PLR1736 unnecessary-dict/list-index-lookup · PLW3301 nested-min-max · PLR6201 literal-membership (preview) |
| **flake8-comprehensions (C4)** | C400-C420, presque tous ✔ (C400 générateur → list, C401/C402, C403/C404, C408 appels `dict()`/`list()`, C413 `list(sorted())`, C414 double cast, C416 compréhension inutile, C417 `map(lambda)`, **C419 compréhension dans `any`/`all`** (court-circuit perdu), C420) |
| **Refurb (FURB)** | FURB101 read-whole-file · FURB103 write-whole-file · FURB113 repeated-append · FURB122 for-loop-writes · **FURB129 readlines-in-for** · FURB131 delete-full-slice · FURB132 check-and-remove-from-set · FURB136 if-expr-min-max · FURB140 reimplemented-starmap · FURB142 for-loop-set-mutations · FURB145 slice-copy · FURB148 unnecessary-enumerate · FURB161 bit-count · FURB171 single-item-membership-test · FURB187 list-reverse-copy · FURB192 sorted-min-max (`sorted(x)[0]` → `min`) … |
| Autres | SIM110 reimplemented-builtin (`any`/`all`) · B909 loop-iterator-mutation (preview) · UP (pyupgrade, souvent indirectement perf) |

**Pylint** (`pylint --output-format=json2`) : peu de règles perf en plus de Ruff (`consider-using-generator`, `use-a-generator`, `consider-using-in`, `consider-using-set-comprehension`, `unnecessary-comprehension` ; **à vérifier**). Ruff suffit. **Django N+1** : la détection statique ne se trouve que dans Semgrep (`python.django.performance.access-foreign-keys`, `upsell-count`, `upsell_earliest_latest` : <https://github.com/semgrep/semgrep-rules/tree/develop/python/django/performance>). Au runtime : `django-nplus1`, `nplusone`, Sentry.

### 3.2 JavaScript / TypeScript : ESLint (MIT)

Invocation : `npx eslint -f json .` ou `-f @microsoft/eslint-formatter-sarif` (le nom complet du package est requis). Oxlint (Rust, `oxlint --format json|sarif` ; **à vérifier** pour sarif) réimplémente une partie de unicorn et convient à un scan rapide.

| Plugin | Règles pertinentes |
|---|---|
| ESLint core | **`no-await-in-loop`** (requêtes séquentielles → `Promise.all`) · `no-loop-func` · `prefer-object-spread` · `no-useless-concat` |
| `eslint-plugin-unicorn` | **`prefer-set-has`** · `prefer-array-find` (`filter()[0]`) · `prefer-array-some` · `prefer-array-flat-map` · `prefer-includes` · `prefer-regexp-test` · `prefer-string-starts-ends-with` · `no-useless-spread` · **`prefer-single-call`** (remplace `no-array-push-push`) · `no-array-reduce` (lisibilité) · `no-new-array` |
| `@creedengo/eslint-plugin` | 15 règles (§2.1) : `no-import-all-from-library`, `limit-db-query-results`, `prefer-collections-with-pagination`, `no-multiple-access-dom-element`… |
| `eslint-plugin-sonarjs` | `sonarjs/slow-regex` (S5852, backtracking) · règles de complexité (**à vérifier** pour l'ID exact par version) |
| `eslint-plugin-react-perf` | `jsx-no-new-object-as-prop`, `jsx-no-new-array-as-prop`, `jsx-no-new-function-as-prop` (re-renders) |
| `@next/eslint-plugin-next` | `no-img-element` (pas de `next/image` = pas d'optimisation), `no-sync-scripts`, `no-page-custom-font` |
| `eslint-plugin-lodash` | `lodash/import-scope` (import complet → bundle) |

### 3.3 C# / .NET : analyseurs Roslyn CA18xx (MIT, inclus dans le SDK .NET 5+)

Source : <https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/performance-warnings> (mise à jour 2026-11-12). Activation : `<AnalysisMode>All</AnalysisMode>` ou `<AnalysisModePerformance>All</AnalysisModePerformance>`. Sortie : `dotnet build /p:ErrorLog=out.sarif%2Cversion=2.1`. Fix : `dotnet format analyzers --diagnostics CA1826 CA1829 …`.

Liste complète : CA1802 littéraux · **CA1805** initialisation inutile · CA1806 résultat ignoré · CA1810 · CA1812 · CA1813 · CA1814 tableaux en escalier · CA1815 · CA1819 propriétés renvoyant des tableaux · CA1820 · CA1821 finaliseurs vides · **CA1822 membres static** · CA1823 · CA1824 · **CA1825 tableaux vides (`Array.Empty`)** · **CA1826 propriété plutôt que méthode LINQ** · **CA1827 `Any` plutôt que `Count`** · **CA1828** `AnyAsync` · **CA1829 `Length`/`Count` plutôt que `Count()`** · CA1830 · CA1831-1833 `AsSpan` · **CA1834 `Append(char)`** · CA1835 overloads `Memory` · **CA1836 `IsEmpty`** · CA1837 · CA1838 · CA1839 · CA1840 · CA1841 · CA1842 · CA1843 · CA1844 · **CA1845 `string.Concat` sur span** · CA1846 `AsSpan` plutôt que `Substring` · **CA1847 char literal** · **CA1848 `LoggerMessage`** · CA1849 async dans async · CA1850 `HashData` static · **CA1851 énumérations multiples d'`IEnumerable`** · CA1852 sceller · **CA1853 / CA1854 `TryGetValue`** · CA1855 · CA1856 · CA1857 · CA1858 `StartsWith` · CA1859 types concrets · **CA1860 éviter `Any()`** · **CA1861 tableaux constants en argument** · **CA1862 comparaisons insensibles à la casse** · CA1863 `CompositeFormat` · CA1864 `TryAdd` · **CA1865-CA1867 overload char** · CA1868 `Contains` inutile sur set · **CA1869 réutiliser `JsonSerializerOptions`** · CA1870 `SearchValues` · CA1871 · CA1872 · **CA1873 logging coûteux** · CA1874 `Regex.IsMatch` · CA1875 `Regex.Count` · CA1876 `AsParallel` dans `foreach` · CA1877 `Path.Combine` · CA1878. Ajouter **creedengo C#** (`Creedengo`, 15 règles, la plupart avec code fix) et, en option, Roslynator / Meziantou.Analyzer (MA0020, MA0029… **à vérifier**).

**EF Core** (N+1, `ToList()` avant `Where`, absence d'`AsNoTracking`) : aucun analyseur standard fiable, donc **règles maison**.

### 3.4 Java : PMD, SpotBugs, SonarQube, creedengo

| Outil | Règles | Invocation / sortie | Installation |
|---|---|---|---|
| **PMD 7** `category/java/performance.xml` (25 règles, <https://pmd.github.io/pmd/pmd_rules_java_performance.html>) | AppendCharacterWithChar · AvoidArrayLoops · AvoidCalendarDateCreation · AvoidFileStream · **AvoidInstantiatingObjectsInLoops** · BigIntegerInstantiation · ConsecutiveAppendsShouldReuse · ConsecutiveLiteralAppends · InefficientEmptyStringCheck · InefficientStringBuffering · **InsufficientStringBufferDeclaration** · OptimizableToArrayCall · RedundantFieldInitializer · StringInstantiation · StringToString · TooFewBranchesForSwitch · UseArraysAsList · UseIndexOfChar · UseIOStreamsWithApacheCommonsFileItem · UselessStringValueOf · **UseStringBufferForStringAppends** · UseStringBufferLength (+ dépréciées AddEmptyString, UseArrayListInsteadOfVector) | `pmd check -d src -R category/java/performance.xml -f sarif` (ou `-f json`) | zip CLI (Java 8+), sources seules sans compilation |
| **SpotBugs** PERFORMANCE (37 patterns, <https://spotbugs.readthedocs.io/en/latest/bugDescriptions.html>) | DM_STRING_CTOR · DM_GC · DM_BOXED_PRIMITIVE_* · BX_* · **SBSC_USE_STRINGBUFFER_CONCATENATION** · **IIL_PREPARE_STATEMENT_IN_LOOP** · **IIL_PATTERN_COMPILE_IN_LOOP(_INDIRECT)** · IIL_ELEMENTS_GET_LENGTH_IN_LOOP · **WMI_WRONG_MAP_ITERATOR** (`keySet`+`get`) · ITA_INEFFICIENT_TO_ARRAY · SS_SHOULD_BE_STATIC · SIC_INNER_SHOULD_BE_STATIC* · DMI_BLOCKING_METHODS_ON_URL · DMI_COLLECTION_OF_URLS · UPM/UUF/URF (code mort) · UM_UNNECESSARY_MATH · IIO_INEFFICIENT_(LAST_)INDEX_OF · HSC_HUGE_SHARED_STRING_CONSTANT … | `spotbugs -textui -sarif=out.sarif -effort:max <classes/jar>` | **Requiert le bytecode compilé**, moins adapté à un scan rapide |
| **SonarQube / SonarLint** | Ex. Java S1643 concaténation en boucle, S2864 `entrySet`, S1155 `isEmpty()`, S4248 regex recompilée (**ID à vérifier**) | Serveur SQ ; SonarLint CLI n'existe plus en standalone | Lourd. Réservé à creedengo-java/python/php |
| **creedengo-java** | GCI1, 2, 3, 5, 27, 28, 32, 69, 72, 74, 76, 77, 78, 79, 94 | Plugin SQ (Docker) | Lourd |

Recommandation : **PMD (sources seules) plus nos règles ast-grep** reprenant GCI1, 72, 74, 77, 79 et le N+1 JPA (`@OneToMany(fetch = EAGER)`, accès lazy en boucle).

### 3.5 Go : staticcheck, go-critic, golangci-lint

| Outil | Règles perf | Invocation |
|---|---|---|
| **staticcheck** (<https://staticcheck.dev/docs/checks/>) | **SA6000** `regexp.Match` en boucle · SA6001 index de map par `[]byte` · **SA6002** `sync.Pool` de non-pointeurs · SA6003 `[]rune(s)` avant range · **SA6005** `strings.ToLower` pour comparer (→ `EqualFold`) · SA6006 `io.WriteString` d'un `[]byte` · S1029, S1030, S1025, S1001, S1011, QF1012, SA4027 | `staticcheck -f json ./...` (sarif également disponible, **à vérifier**) |
| **go-critic** tag performance (13, désactivés par défaut, <https://go-critic.com/overview.html>) | appendCombine · equalFold · **hugeParam** · indexAlloc · preferDecodeRune · preferFprint · preferStringWriter · preferWriteByte · rangeExprCopy · **rangeValCopy** · sliceClear · stringXbytes · zeroByteRepeat | via golangci-lint `gocritic: enabled-tags: [performance]` |
| **golangci-lint** v2 | **`prealloc`** (slices non préalloués) · `perfsprint` (`fmt.Sprintf` remplaçable) · **`bodyclose`** (corps HTTP non fermé) · `sqlclosecheck` · `rowserrcheck` · `noctx` · `makezero` | `golangci-lint run --output.json.path=… --output.sarif.path=…` (format v2, **à vérifier**) |

### 3.6 PHP

| Outil | Intérêt perf | Remarque |
|---|---|---|
| **PHPStan** | Peu de règles perf natives (types, code mort) | `phpstan analyse --error-format=json` |
| **PHP_CodeSniffer + WordPress VIP standards** | Sniffs `WordPressVIPMinimum.Performance.*` (NoPaging, OrderByRand, WPQueryParams, FetchingRemoteData, RemoteRequestTimeout, LowExpiryCacheTime…) et `WordPress.DB.SlowDBQuery` (**liste à vérifier**) | `phpcs --report=json` ; utile pour WordPress |
| **Rector** | Auto-refactorings (code mort, modernisation) | Moteur de **fix** PHP réutilisable |
| **Exakat / PHP Inspections (EA Extended)** | Nombreuses inspections perf (`in_array` en boucle, `array_merge` en boucle, `count()` dans le for) | Exakat lourd ; EA est un plugin PhpStorm |
| **creedengo-php** | GCI2, 3, 4, 35, 67, 69, 72, 74 | Plugin SQ |

→ **Règles maison** nécessaires (ast-grep supporte PHP) : `count()` dans la condition de `for` (GCI3), requête dans une boucle (GCI72), `SELECT *` (GCI74), `array_merge` en boucle, Eloquent N+1 (`->get()` puis accès relationnel sans `with()`), `file_get_contents` HTTP sans cache.

### 3.7 Rust : clippy (`cargo clippy --message-format=json`, SARIF via `clippy-sarif`)

Groupe `clippy::perf` (warn par défaut). Extraits : `box_collection`, `boxed_local`, `cmp_owned`, `cloned_ref_to_slice_refs`, `collapsible_str_replace`, `drain_collect`, `expect_fun_call`, `extend_with_drain`, `format_in_format_args`, `iter_overeager_cloned`, `large_const_arrays`, `large_enum_variant`, `manual_memcpy`, `manual_retain`, `manual_str_repeat`, `map_entry`, `redundant_allocation`, `slow_vector_initialization`, `to_string_in_format_args`, `unnecessary_to_owned`, `useless_vec`, `vec_init_then_push` (**liste à vérifier sur <https://clippy.rust-lang.org/>**, qui est la source de vérité ; certaines lints ont changé de groupe, par ex. `single_char_pattern` est passée en pedantic).

### 3.8 SQL

| Outil | Ce qu'il détecte | Invocation |
|---|---|---|
| **sqlfluff** (MIT) | Surtout du style. **AM04 `ambiguous.column_count`** (`SELECT *`), ST05 (sous-requêtes), RF (références) | `sqlfluff lint --dialect postgres --format json` |
| **sqlcheck** (Dintyala, Narechania, Arulraj, SIGMOD 2020, <https://arxiv.org/abs/2004.10232>) | Anti-patterns logiques, physiques et de données (`SELECT *`, index manquants, valeurs multiples dans une colonne, `ORDER BY RAND`, pattern matching `LIKE '%x'`…), avec niveau de risque `-r 1..3` | `sqlcheck -f q.sql` (C++ à compiler, maintenance faible) |
| **squawk** | Migrations Postgres (réécritures de table, verrous) | `squawk --reporter json` ; npm/pip `squawk-cli` ; Linux et macOS seulement |
| **EXPLAIN** (runtime) | Seq scan, index manquant | Dans notre harnais (SQLite/Postgres) |

### 3.9 Multi-langages et moteurs de règles maison

| Moteur | Pour | Contre |
|---|---|---|
| **ast-grep** (`sg`, MIT, Rust, tree-sitter) | Règles YAML lisibles, **rewrite intégré (fix)**, `--json`, ≈ 25 langages dont JS/TS, Py, Java, C#, PHP, Go, Rust ; binaire npm/pip/cargo | Pas d'analyse de flux de données (taint) |
| **Semgrep CE** (LGPL-2.1) / **Opengrep** (fork LGPL, 2025) | `--sarif` / `--json`, `fix:`, patterns multi-lignes, metavariables, intra-procédural | Le registre `semgrep-rules` est sous **« Semgrep Rules License »** restrictive depuis fin 2024 (**à vérifier**) : écrire nos propres règles |
| **tree-sitter** direct | Contrôle total | Coûteux à développer en 48 h |

→ **Choix recommandé : ast-grep** pour nos règles maison (détection et fix dans le même YAML, rapide, zéro serveur). Semgrep en option pour les règles qui ont besoin de `pattern-inside` avancé.

### 3.10 Front-end : Lighthouse, EcoIndex, GreenIT-Analysis

| Outil | Mesure | Invocation |
|---|---|---|
| **Lighthouse** (Apache-2.0) | Audits `total-byte-weight`, `unused-javascript`, `unused-css-rules`, `uses-text-compression`, `uses-long-cache-ttl`, `uses-responsive-images`, `offscreen-images`, `modern-image-formats`, `dom-size`, `bootup-time`, `mainthread-work-breakdown`, `legacy-javascript`, `duplicated-javascript`, `third-party-summary`. Depuis LH 12, plusieurs audits migrent vers des « insights » (`image-delivery-insight`, `cache-insight`, `dom-size-insight`… **à vérifier** selon la version). | `npx lighthouse URL --output=json --chrome-flags="--headless"` |
| **EcoIndex** (CNUMR, <https://www.ecoindex.fr/comment-ca-marche/>) | 3 entrées : **nœuds DOM** (hors enfants `svg`), **requêtes** (`Network.loadingFinished`), **poids** (somme `encodedDataLength` + HTML). Poids **3/2/1**. `EcoIndex = 100 − (3·Q_DOM + 2·Q_req + Q_ko)/6`, quantiles calibrés sur ≈ 500 000 URL HTTP Archive. Base ≈ **2 gCO2e et 3 cl d'eau par page vue**, modulée par le score (formules `GES = 2 + 2·(50 − EI)/100`, `eau = 3 + 3·(50 − EI)/100` et seuils A-G **à vérifier dans `ecoindex_python`**). | `ecoindex-cli` (Python) ou `ecoindex_js` |
| **GreenIT-Analysis** (extension) | EcoIndex plus vérification d'environ 24 bonnes pratiques RWEB | Extension navigateur ; version CLI `greenit-analysis-cli` (**à vérifier**) |
| **CO2.js** (Green Web Foundation) | Octets → gCO2e (SWD v4 par défaut, ou 1byte) | `npm i @tgwf/co2` |

### 3.11 Synthèse d'intégration

| Langage | Linter(s) intégrés | Nb approx. de règles perf exploitables | Auto-fix natif | Format | Coût d'installation |
|---|---|---|---|---|---|
| Python | Ruff | ≈ 70 (PERF 6, FURB ≈ 35, C4 19, RUF/PL ≈ 12) | ✅ majoritaire | json, sarif | `pip install ruff` (≈ 10 Mo) |
| JS/TS | ESLint core + unicorn + creedengo + react-perf | ≈ 35 | ✅ partiel | json, sarif | npm |
| C# | Roslyn CA18xx + creedengo | ≈ 75 + 15 | ✅ beaucoup | sarif natif | SDK .NET |
| Java | PMD performance | 25 | ❌ | json, sarif | zip Java |
| Go | staticcheck + go-critic + golangci (prealloc, bodyclose) | ≈ 30 | partiel | json, sarif | `go install` |
| PHP | PHPStan, phpcs (VIP), Rector | faible | Rector | json | composer |
| SQL | sqlfluff (+ sqlcheck) | ≈ 5 pertinentes | sqlfluff fix (style) | json | pip |
| Front | Lighthouse + EcoIndex | ≈ 15 audits | ❌ | json | npm + Chrome |

---

## 4. Méthodes et outils de mesure

### 4.1 Outils

| Outil | Principe | Granularité | OS | Licence | Utilisable pour nous ? |
|---|---|---|---|---|---|
| **RAPL** (Intel depuis Sandy Bridge, AMD depuis Zen) | Compteurs MSR d'énergie : package, cores (PP0), uncore/GPU (PP1), DRAM (serveurs) | Machine / socket, ≈ 1 ms | Linux `/sys/class/powercap/intel-rapl`, `perf stat -e power/energy-pkg/`; Windows via le driver Hubblo | - | ✅ référence pour les benchmarks Linux bare-metal. **Indisponible dans la plupart des VM cloud et dans WSL2** |
| **Scaphandre** (Hubblo, Rust) | RAPL + `/proc/PID/stat`, attribution par processus. Exporters Prometheus, JSON, stdout… | Processus | Linux ; Windows en version « early stage » (installe le driver RAPL signé) | Apache-2.0 | ✅ pour attribuer par processus |
| **PowerJoular** (Ada) / **JoularJX** (agent Java) / **JoularCore** | RAPL (powercap), nvidia-smi, modèles Raspberry Pi. JoularJX : énergie **par méthode Java** par échantillonnage | Processus / méthode | Linux ; JoularJX sous Windows via WinPowerMonitor et le driver Hubblo | GPL-3.0 (**à vérifier**) | ✅ pour les benchs Java (attribution par méthode, utile pour le jury) |
| **CodeCarbon** (Python) | RAPL, Intel Power Gadget, NVML ; sinon modèle TDP. **Fallback : 50 % du TDP** sans psutil ; TDP × charge CPU avec psutil ; CPU absent du registre (2 000+ modèles) → threads × 4 W (**à vérifier**). **RAM : 5 W par barrette x86 / 1,5 W ARM** (v3) ; ancien modèle 3 W pour 8 Go. Intensité carbone par pays (mix énergétique) | Process / bloc de code (`EmissionsTracker`) | Linux, macOS, Windows | MIT | ✅ **le plus simple multi-OS** pour notre harnais Python. Sur Windows, il faut le fallback TDP (précision faible) |
| **Kepler** (CNCF, k8s) | Réécrit de zéro en v0.10.0 (2025). Après la réécriture, n'attribue que l'usage CPU **actif** par workload | Pod / conteneur | Linux k8s | Apache-2.0 | ❌ hors périmètre hackathon |
| **Green Metrics Tool** (Green Coding Solutions) | `usage_scenario.yml` (Docker compose et étapes), providers RAPL, IPMI, PSU, Docker CPU, ML-model. Projet compagnon **Eco-CI** (énergie des jobs GitHub Actions par modèle) | Scénario | Linux | AGPL-3.0 | ✅ inspiration pour le format de nos scénarios de bench |
| **Windows E3** (Energy Estimation Engine) | `powercfg /srumutil /output x.csv` (admin) : énergie **estimée** par application (CPU, réseau, écran en mJ) via SRUM. Granularité horaire (**à vérifier**) | Application | Windows 10/11 | - | ~ ordre de grandeur pour comparer avant/après sur un long run, pas pour des microbenchs |
| **Intel Power Gadget** | Lecture RAPL Windows et macOS | Machine | - | - | ❌ **abandonné par Intel** (remplacé par Intel PCM, **à vérifier**). LibreHardwareMonitor lit aussi la puissance package via MSR sous Windows (admin) |
| **Cloud Carbon Footprint** | Factures et usage cloud → kWh → CO2 via coefficients (§4.3) | Service cloud | - | Apache-2.0 | ✅ **ses coefficients** pour notre modèle d'estimation |
| **Boavizta API** (BoaviztAPI) | Impacts **intrinsèques** (fabrication) et d'usage bottom-up : serveurs, instances cloud (`/v1/cloud/instance`), terminaux. Multicritère (GWP, ADP, PE) | Composant / instance | API HTTP, Docker | AGPL-3.0 (**à vérifier**) | ✅ pour le terme **M** du SCI |
| **EcoIndex / Lighthouse / CO2.js** | Voir §3.10 | Page | - | - | ✅ front |
| **CodeGreen** | Profileur utilisé par DR. GREENS (fin, faible bruit) | Fonction | Linux (**à vérifier**) | - | À évaluer |

**Conséquence pratique** : notre poste de dev est Windows 11 et la CI GitHub Actions tourne en VM (pas de RAPL). Le harnais doit donc **(1) mesurer des proxies robustes et portables** : temps CPU utilisateur+système, wall-time, pic RSS, allocations, octets I/O, **nombre de requêtes SQL et HTTP**, octets réseau ; **(2) les convertir en énergie avec un modèle documenté** (§4.3) ; **(3) utiliser RAPL quand il est disponible** (Linux natif, ou Windows avec le driver Hubblo) pour **calibrer** le modèle sur quelques paires. C'est l'approche de CCF et de CodeCarbon, et elle est défendable devant un jury. Le papier « It's Not Easy Being Green » (<https://arxiv.org/html/2410.05460v4>) montre en outre qu'**à nombre de cœurs fixé, l'énergie est proportionnelle au temps d'exécution** (189,8 ± 0,5 W constant dans tous leurs benchmarks mono-cœur ; doubler les cœurs actifs n'ajoute qu'environ 31 W ; la DRAM ne représente que 2 à 8 % de l'énergie CPU). Le temps CPU est donc un bon proxy de l'énergie CPU.

### 4.2 Intensité carbone de l'électricité

| Zone | Valeur | Périmètre | Source |
|---|---|---|---|
| **France 2024** | **21,7 gCO2e/kWh** | Production, émissions directes (RTE, bilan définitif ; première estimation 21,3) | RTE Bilan électrique 2024 <https://assets.rte-france.com/analyse-et-donnees/2025-09/BE2024 - Principaux Résultats.pdf> |
| France 2025 | 19,6 gCO2e/kWh | Idem | RTE Bilan 2025 (cité dans la presse, **à vérifier**) |
| France 2011-2023 | 45 gCO2e/kWh (moyenne) | Idem | RTE |
| **France, ADEME Base Empreinte « mix moyen 2024 »** | **51,9 gCO2e/kWh** | **ACV, consommation** (amont et pertes compris), lissé 2021-2024 | <https://projetcelsius.com/blog/facteur-emission-electricite-france/> (source secondaire, **ID d'élément à vérifier** sur base-empreinte.ademe.fr) |
| France, ADEME « mix moyen 2025 » | 46,1 gCO2e/kWh | ACV, lissé 2022-2025 | idem (dépôt `publicodes-commun`, **à vérifier**) |
| **UE-27 2024** | **213 gCO2/kWh** | Production | Ember European Electricity Review 2025 <https://ember-energy.org/latest-insights/european-electricity-review-2025/2024-at-a-glance/> |
| États-Unis 2024 | 361 à 384 g | Production | Ember (deux rapports) |
| **Monde 2024** | **473 gCO2/kWh** (484 en 2023) | Production | Ember Global Electricity Review 2025 <https://ember-energy.org/latest-insights/global-electricity-review-2025/global-electricity-trends/> |
| Monde (défaut SWD v4) | 494 gCO2e/kWh | Ember « World » (2022) | <https://sustainablewebdesign.org/estimating-digital-emissions/> |

**Recommandation** : par défaut **France ACV = 52 gCO2e/kWh** (cohérent avec l'affichage environnemental et l'ADEME). Proposer en paramètre « FR production 21,7 », « UE 213 » et « Monde 473 », et **toujours afficher l'hypothèse**. Le SCI demande une intensité marginale ; à défaut, préciser qu'il s'agit d'une moyenne.

### 4.3 Coefficients pour le modèle d'estimation énergétique

**Calcul (serveur / cloud), Cloud Carbon Footprint** (<https://www.cloudcarbonfootprint.org/docs/methodology>) :

| Paramètre | AWS | GCP | Azure |
|---|---|---|---|
| W par vCPU à 0 % (min) | 0,74 | 0,71 | 0,78 |
| W par vCPU à 100 % (max) | 3,5 | 4,26 | 3,76 |
| PUE | 1,135 | 1,1 | 1,185 (1,125 en annexe, incohérence de la page) |

- `W_moy = W_min + u × (W_max − W_min)` ; u = 50 % par défaut. `Wh = W_moy × vCPU·h`.
- **Mémoire : 0,392 W/Go** (0,000392 kWh par Go·h).
- **Stockage : HDD 0,65 Wh/To·h, SSD 1,2 Wh/To·h** (**à vérifier** : la page donne Wh/To, à interpréter par heure).
- **Réseau (intra-cloud) : 0,001 kWh/Go.**

**Poste local** (estimation à défaut de RAPL, approche CodeCarbon) : `P_CPU ≈ TDP × charge CPU`, ou 50 % du TDP sans mesure de charge. Ordre de grandeur par cœur actif (**dérivé**, à calibrer par RAPL) : laptop 15-28 W TDP pour 4-8 cœurs, soit ≈ 2-5 W par cœur ; desktop 65-125 W pour 6-16 cœurs, soit ≈ 5-10 W par cœur. RAM : 5 W par barrette (≈ 0,3-0,6 W/Go). **Pour transformer un gain de temps CPU en énergie** : `ΔE (kWh) = Δt_CPU (s) × P_par_cœur (W) / 3,6e6`, plus `PUE` côté serveur.

**Transfert de données (réseau + terminaux)** :

| Modèle | kWh/Go | Détail | Source |
|---|---|---|---|
| **Sustainable Web Design v4** (défaut CO2.js depuis v0.11) | **0,300 au total** | Opérationnel : DC 0,055, réseau 0,059, terminal 0,080 (= 0,194). Intrinsèque : DC 0,012, réseau 0,013, terminal 0,081 (= 0,106). `E/page = B × nouveaux + B × récurrents × (1 − cache)` | <https://sustainablewebdesign.org/estimating-digital-emissions/> |
| SWD v4, opérationnel réseau seul | 0,059 | Pour isoler le réseau | idem |
| **1byte (Shift Project, implémentation CO2.js)** | DC **0,072** ; réseau = moyenne (filaire 0,429 ; Wi-Fi 0,152 ; 4G 0,884) = **0,488** ; terminaux 0,13 (non utilisé) | 7,2e-11, 4,29e-10, 1,52e-10, 8,84e-10, 1,3e-10 kWh/octet ; intensité DC 519 g, réseau 475 g | <https://github.com/thegreenwebfoundation/co2.js/blob/main/src/1byte.js> |
| **CCF réseau cloud** | 0,001 | Seulement dans le cloud, hors accès et terminal | CCF |

**Choix recommandé** : SWD v4, opérationnel seul (0,194 kWh/Go) ou total (0,300 kWh/Go), pour les **octets transférés vers l'utilisateur** ; CCF (0,001 kWh/Go) pour le **trafic interne** (app ↔ BDD, app ↔ API). L'écart de deux ordres de grandeur entre modèles est **documenté dans la littérature** et doit apparaître dans le rapport (bande basse et bande haute).

**SCI par requête** : `SCI = (E_CPU + E_RAM + E_réseau) × PUE × I + M/R`, avec M tiré de Boavizta (instance) ou forfaitaire, R = 1 requête ou 1 000 requêtes.

**Exemple chiffré** (pour le README, calcul indicatif) : supprimer un N+1 qui fait 101 requêtes SQL au lieu de 2, à environ 0,5 ms de CPU BDD et 1 ms d'aller-retour réseau par requête, économise ≈ 50 ms de CPU BDD par appel. À 100 000 appels par jour et 4 W par cœur, cela donne 50e-3 × 4 × 1e5 / 3,6e6 ≈ **5,6 Wh/jour**, soit ≈ 2 kWh/an, ≈ 0,1 kgCO2e/an en France (ACV), ≈ 1 kgCO2e/an au mix mondial. Les vrais gains viennent surtout de la **latence** et du **dimensionnement** (moins de serveurs). C'est un argument d'honnêteté à présenter.

---

## 5. Datasets académiques et benchmarks (à réutiliser, pas à refaire)

| Dataset / étude | Contenu | Langages | Taille | Licence | Réutilisation pour GreenSkill |
|---|---|---|---|---|---|
| **Pereira et al.** « Energy efficiency across programming languages » (SLE 2017) et « Ranking programming languages by energy efficiency » (SCP 205, 2021) <https://web.fe.up.pt/~jacome/downloads/SCP21.pdf> | 10 problèmes CLBG, 27 langages, RAPL. Énergie normalisée à C : **C 1,00 · Rust 1,03 · C++ 1,34 · Java 1,98 · Go 3,23 · C# 3,14 · JavaScript 4,45 · TypeScript 21,50 · PHP 29,30 · Lua 45,98 · Python 75,88** (temps : Python 71,90, JS 6,52) | 27 | 10 programmes × 27 | Données publiques (**à vérifier**) | Contexte seulement. **À nuancer** : « It's Not Easy Being Green » (arXiv 2410.05460) montre que l'écart vient de l'**implémentation** (parallélisme, librairies : Boost vs PCRE 8,9×, TS séquentiel vs JS sur 28 cœurs → 21×) et non du langage. **Ne pas recommander « changez de langage »** |
| **PIE** (Shypula et al., ICLR 2024) <https://arxiv.org/abs/2302.07867> | Paires (lent → rapide) de soumissions CodeNet, avec tests, temps mesurés sous **gem5** (42,8 M simulations). Meilleure méthode : 6,86× de speedup moyen, contre 3,66× pour l'humain moyen | C++ (dérivés Python : Pie-Perf) | **77 967 paires d'entraînement** (1 474 problèmes), 2 544 validation, **978 test** | CodeNet Apache-2.0 ; PIE **à vérifier** | Source de paires **algorithmiques** C++ et Python : 20-50 paires pour valider la généralisation hors web |
| **ECCO** (Waghjale et al., EMNLP 2024) <https://arxiv.org/abs/2407.14044>, <https://github.com/CodeEff/ECCO> | Édition historique et génération NL ; exécution reproductible via **Judge0** | Python | **> 50 000 paires, ≈ 1 300 problèmes**, 3,1 tests publics + 17,3 privés en moyenne | **à vérifier** | Bon pour tester le **mode « fix »** sur du Python algorithmique ; réutiliser leur protocole Judge0 |
| **EffiBench** (Huang et al., NeurIPS 2024) <https://arxiv.org/abs/2402.02037> | Problèmes LeetCode « efficiency-critical » avec solution canonique | Python | **1 000** | **à vérifier** | Validation externe du skill sur du code généré par LLM |
| **EffiBench-X** (2025) <https://arxiv.org/abs/2505.13004> | Multi-langages, problèmes de compétition (Aizu, AtCoder, CodeChef, Codeforces, LeetCode) | **Python, C++, Java, JavaScript, Ruby, Go** | **623 problèmes** | **à vérifier** | **Le seul multi-langages** qui recoupe nos cibles (Java, JS, Go, Python). Sous-ensemble de 30 problèmes × 4 langages pour l'éval externe |
| **Mercury** (Du et al., NeurIPS 2024 D&B) | LeetCode avec distribution des runtimes humains (score « Beyond ») | Python | **1 889 tâches** (256 en éval) | **à vérifier** (CC BY-NC ?) | Métrique de percentile runtime réutilisable |
| **EvalPerf / DPE** (Liu et al., COLM 2024) <https://evalplus.github.io/evalperf.html> | Tâches HumanEval+/MBPP+ avec **entrées qui stressent la performance** (« Synthesizing a Synthesizer »), score DPS percentile | Python | **118-121 tâches** | EvalPlus Apache-2.0 (**à vérifier**) | **Technique SaS** à réutiliser pour générer des entrées de forte charge dans notre harnais |
| **SOAP / EffiLearner** (Huang et al., NeurIPS 2024) <https://arxiv.org/abs/2405.15189> | Auto-optimisation guidée par profil. StarCoder2-15B sur EffiBench : temps 0,93 → 0,12 s (**−87,1 %**), mémoire 22,02 → 2,03 Mo·s (**−90,8 %**) | Python | - | **à vérifier** | Valide la **boucle génération → profilage → raffinement** pour notre mode fix |
| **GSO** (NeurIPS 2025 D&B) <https://arxiv.org/abs/2505.23671> | Tâches d'optimisation **au niveau dépôt** tirées de vrais commits, avec tests de perf. Moins de 5 % de succès des agents | Python, C/C++ (dépôts réels) | **102 tâches, 10 dépôts** | **à vérifier** | Proche de notre usage (dépôt réel), mais attention à la reproductibilité |
| **SWE-Perf** (ICML 2026) <https://swe-perf.github.io> | Instances issues de PR de perf réelles | Python | **140 instances, 9 dépôts** | **à vérifier** | Idem. Un audit de 2026 (<https://huggingface.co/papers/2607.01211>) montre que les patchs de référence ne restent valides en rejeu inter-machines que pour **39/102 GSO** et **11/140 SWE-Perf**. **Leçon : mesures appariées et répétées obligatoires** |
| **Energy smells taxonomy** (Mehditabar et al., 2026) <https://arxiv.org/html/2604.04809v1> | 21 428 paires Python profilées en énergie (`perf`), temps et mémoire ; 3 000 classées en 12 catégories et 65 causes | Python | 21 428 / 3 000 | Zenodo 10.5281/zenodo.18896365 (**licence à vérifier**) | **Source de paires mesurées en énergie** : reprendre 20-30 paires des catégories C9 (accès externes) et C5/C6 comme validation externe |
| **DR. GREENS** (2026) <https://github.com/SMART-Dal/Energy-Smell-Detection-with-Agents-Skills> | 230 cas de réparation mesurés, 258 réparations évaluées, analyseur 40 règles AST, vérificateur | Python | 230 / 258 | **à vérifier** | Comparer nos règles Python à leur analyseur ; reprendre le **protocole apparié 9 × ≈ 3 s, IC 95 %** |
| **Cruz & Abreu**, catalogue d'energy patterns mobiles (EMSE 24(4), 2019) <https://tqrg.github.io/energy-patterns/> | **22 patterns** tirés de 1 027 apps Android et 756 iOS : Dark UI Colors, Dynamic Retry Delay, Avoid Extraneous Work, Race-to-idle, Open Only When Necessary, **Push Over Poll**, Power Save Mode, Power Awareness, **Reduce Size**, WiFi Over Cellular, **Suppress Logs**, **Batch Operations**, **Cache**, **Decrease Rate**, User Knows Best, Inform Users, Enough Resolution, Sensor Fusion, Kill Abnormal Tasks, No Screen Interaction, Avoid Extraneous Graphics and Animations, Manual Sync On Demand | Android/iOS | 22 patterns | CC (site) | Plusieurs s'appliquent au web : push plutôt que poll, batch, cache, reduce size, decrease rate, dynamic retry delay (backoff) |
| **Islam et al.**, énergie du code généré par 20 LLM (2025) <https://arxiv.org/abs/2505.20324> | 878 problèmes LeetCode. Les solutions humaines sont **1,17× plus efficaces** que DeepSeek-v3 et **1,21×** que GPT-4o, plus de 2× que Grok-2 et Gemini-1.5-Pro ; **jusqu'à 450×** plus d'énergie pour le code LLM en DP, backtracking et manipulation de bits | (Python, **à vérifier**) | 878 | - | Argument « pourquoi un skill green » |
| **Apsan et al.** (2025) <https://arxiv.org/abs/2509.10099> | 6 LLM contre des humains en Python sur 3 plateformes. L'humain est meilleur de 16 % sur serveur et 3 % sur Raspberry Pi, le LLM meilleur de 25 % sur PC. **Aucun LLM ne bat l'expert green** | Python | - | - | Idem |
| **Cursaru & Duits**, Code Llama (2024) <https://arxiv.org/abs/2405.03616> | **Demander « du code économe en énergie » n'améliore pas, voire dégrade** | C++, JS, Python | - | - | **Justifie des règles explicites** plutôt qu'un simple prompt « sois green » |
| **Solovyeva et al.** (FORGE 2025) | Copilot et LLM frontier en Python, Java et C++, sur Mac et PC : parfois meilleurs que l'humain, selon le langage | 3 | - | - | Nuance |
| **Emami et al.** (ICSE 2027) <https://arxiv.org/abs/2610.32891> | Voir §1.6 : 38 configurations sur 44 plus énergivores que la référence humaine ; point d'équilibre ≈ 200 000 exécutions | Python | 1 000 | - | **Cibler les points chauds**, limiter les tokens |

**Lacune confirmée** : **aucun dataset public de paires mauvais/bon code web/backend** (ORM N+1, pagination, cache HTTP, compression, polling, fetch séquentiels, bundle, sérialisation) avec mesures. Les datasets existants sont **algorithmiques** (compétition) ou **mono-dépôt Python**. → Notre dataset multi-langages orienté I/O, DB et réseau est **original**. Il faut l'adosser au protocole de mesure de DR. GREENS et EvalPerf, et le compléter par **un échantillon externe** (≈ 30 paires EffiBench-X JS/Java/Go/Python + ≈ 20 paires de la taxonomie energy smells C9/C5/C6) pour montrer la généralisation.

---

## 6. Recommandations

### 6.1 Construire vs réutiliser (priorisé)

| Prio | Élément | Décision | Justification |
|---|---|---|---|
| P0 | **Orchestrateur de scan** (CLI `greenskill scan --json/--sarif`) | **CONSTRUIRE** | Aucun concurrent n'en a. Il lance Ruff, ESLint, Roslyn, PMD, staticcheck/go-critic, sqlfluff et nos règles ast-grep, puis normalise en SARIF 2.1 avec mapping `GS-xxx`. |
| P0 | **Règles maison ast-grep** pour les trous : N+1 ORM (Django, SQLAlchemy, Eloquent, JPA, EF Core, Prisma/Sequelize/TypeORM), requête ou fetch en boucle, `SELECT *` et absence de `LIMIT`, pagination absente, `await` séquentiel, polling `setInterval` + fetch, `readFileSync` ou I/O bloquant dans un handler, JSON re-sérialisé, regex compilée en boucle, client HTTP ou BDD créé par requête, logs debug en prod, absence de compression ou de cache dans la config Express/Flask/Spring/ASP.NET | **CONSTRUIRE** | ≈ 40 règles × langage. ast-grep permet **détection + rewrite** dans le même YAML. |
| P0 | **Base de connaissances `rules/*.yaml`** : ID, titre, catégorie (taxonomie energy smells C1-C12 + I/O/réseau/DB), langages, ressource (CPU/mém/I/O/réseau/DB), sévérité, **gain mesuré** (lien vers la paire du dataset), refs (creedengo GCIxx, RWEB_xxxx, RGESN x.y, GSF pattern, linter natif), fix (déterministe ou guidé LLM), faux positifs connus | **CONSTRUIRE** (réutiliser les **ID** creedengo, RWEB et RGESN) | Traçabilité et **vérification des ID cités** (leçon skill-nr). |
| P0 | **SKILL.md** déclenché par « réduis la consommation de… » et `/greenskill-analyser` : (1) scan déterministe ; (2) tri par impact × hotness ; (3) fix déterministes appliqués ; (4) fix LLM guidés par la règle et ses exemples, sur les seuls points chauds ; (5) vérification par les tests existants ou des tests différentiels générés ; (6) rapport avec gains estimés (kWh, gCO2e, octets, requêtes) et hypothèses | **CONSTRUIRE** | Différenciation centrale. Rester sobre en tokens (leçon Emami et al.). |
| P1 | **Dataset de paires mauvais/bon** (≥ 3 par anti-pattern prioritaire, 7 langages) avec **benchmarks** (hyperfine ou pytest-benchmark, JMH, BenchmarkDotNet, `go test -bench`, Benchmark.js/tinybench, PHPBench), comptage des requêtes SQL et HTTP, octets, RSS ; RAPL quand il est disponible | **CONSTRUIRE** | Inexistant pour le web/backend. Preuve des gains. Protocole : warmup, ≥ 9 répétitions appariées, médiane et IC 95 %. |
| P1 | **Modèle d'estimation énergie et CO2** (§4.3) | **RÉUTILISER** les coefficients CCF, SWD v4, CodeCarbon, ADEME/RTE/Ember ; **construire** la formule SCI par requête | Sources citables, hypothèses affichées. |
| P1 | **Harnais d'évaluation** : précision et rappel du scanner sur le dataset et sur des dépôts réels annotés ; taux de fix corrects (tests verts) ; gain médian mesuré ; taux de déclenchement du skill (prompts positifs et négatifs) ; validation externe (EffiBench-X, energy smells) | **CONSTRUIRE**, en réutilisant les **entrées de forte charge** à la EvalPerf/SaS et le **protocole apparié** de DR. GREENS | Aucun concurrent green ne publie précision, rappel et gains. |
| P2 | Front : Lighthouse + EcoIndex (+ CO2.js) sur une URL locale | **RÉUTILISER** (wrapper) | Mature. |
| P2 | Plugins creedengo ESLint et NuGet | **RÉUTILISER** | Légers, IDs officiels. Les plugins SonarQube sont trop lourds pour 48 h. |
| P2 | Export `.cursor/rules`, `copilot-instructions.md`, `AGENTS.md` depuis la base | **CONSTRUIRE** (script) | Faible coût, montre la portabilité (comme skill-nr). |
| P3 | Hooks `PreToolUse` (refus et fix déterministe avant écriture) | **CONSTRUIRE** si le temps le permet | green-claude l'a seulement proposé dans AXES. Nous pouvons le livrer. |
| ✗ | Mesure k8s (Kepler), SonarQube, SpotBugs (bytecode) | **NE PAS FAIRE** | Coût d'installation trop élevé pour le gain. |
| ✗ | Règles « mythes » réfutées par mesure : quotes simples/doubles, `++i` vs `i++`, etc. | **EXCLURE** (et le documenter) | creedengo les a refusées après mesure (GCI66, GCI67). C'est un argument de rigueur. |

### 6.2 Les ≈ 60 anti-patterns à plus fort impact pour des apps web/backend

Légende du gain : **[M]** mesuré dans la source citée ; **[C]** dérivé de la complexité ou du nombre d'appels (à confirmer par notre dataset) ; **[E]** estimation d'ordre de grandeur sans source primaire, **à mesurer**. Langs : Py, JS/TS, Java, C#, PHP, Go, SQL.

| # | Catégorie | Anti-pattern | Langs | Ressource | Gain typique (ordre de grandeur) | Réf. / détection existante |
|---|---|---|---|---|---|---|
| 1 | DB | **N+1 queries** (relation lazy dans une boucle) | Py, JS, Java, C#, PHP, Go | DB, réseau | N+1 → 1 ou 2 requêtes ; ×10-×100 sur les round-trips **[C]** | CRJVM206 🚧, GCI1, eco-review A5, ECO-PY-01, Semgrep `access-foreign-keys` |
| 2 | DB | **Requête SQL dans une boucle** (au lieu de `IN`, batch ou JOIN) | tous | DB, réseau | ×N round-trips **[C]** | **GCI72** (Java, PHP, Py, C#), RWEB_0065 |
| 3 | DB | **`SELECT *`** / colonnes inutiles | SQL + ORM | DB, réseau, mém | Proportionnel aux colonnes en trop ; × plus fort avec BLOB/TEXT **[C]** | **GCI74**, sqlfluff AM04, sqlcheck |
| 4 | DB | **Résultats non bornés** (pas de `LIMIT`/pagination, `.all()`) | tous | DB, mém, réseau | O(table) → O(page) **[C]** | **GCI24**, GCI13, RWEB_0017, ECO-PY-02 |
| 5 | DB | **Filtrer, trier ou compter en mémoire** au lieu du SGBD (`list(qs)` puis `len`, `ToList().Where`) | Py, C#, Java, JS | DB, mém, CPU | Transfert de toute la table **[C]** | GCI91, CA1827/1829, Semgrep `upsell-count` |
| 6 | DB | **Index manquant** sur colonne filtrée ou jointe | SQL | DB CPU, I/O | Scan O(n) → O(log n), souvent ×10-×1000 **[C]** | sqlcheck, EXPLAIN |
| 7 | DB | **Insert/update ligne à ligne** au lieu de bulk ou batch | tous | DB, réseau | ×10-×100 **[E]** | GCI78, ECO-PY-04, RWEB_0065 |
| 8 | DB | **Connexion BDD ouverte par requête** (pas de pool) | tous | CPU, réseau, latence | Handshake TCP + TLS + auth à chaque requête **[C]** | RWEB_0024 |
| 9 | DB | **`Statement` concaténé** au lieu de `PreparedStatement` (re-parse du plan) | Java, PHP, C# | DB CPU | Économise le parse et le plan **[E]** | GCI5, SpotBugs IIL_PREPARE_STATEMENT_IN_LOOP |
| 10 | DB | **Pas de cache** pour des données lues souvent et rarement modifiées | tous | DB, CPU | Ratio hit × coût de la requête (énergie par requête quasi linéaire au miss rate, GCP) **[C]** | RGESN 7.1, RWEB_0016, GSF « Cache static data » |
| 11 | DB | **`ORDER BY RAND()`**, `LIKE '%x'` | SQL | DB CPU | Tri ou scan complet **[C]** | sqlcheck, WordPress VIP OrderByRand |
| 12 | DB | **ORM : tracking inutile** (EF sans `AsNoTracking`, Hibernate sans read-only) | C#, Java | mém, CPU | **[E]** | règle maison |
| 13 | DB | **`COUNT(*)` pour tester l'existence** (`count() > 0` vs `exists`) | tous | DB | Arrêt au premier résultat **[C]** | CA1827/CA1828, Django `.exists()` |
| 14 | DB/Data | **Données sans rétention ni purge**, logs éternels | tous | stockage | Croissance linéaire évitée **[E]** | RGESN 7.2, RWEB_0079, CRJVM207 |
| 15 | Réseau | **`await` séquentiel dans une boucle** (fetch, DB) | JS/TS, Py, C# | latence, connexions | Latence N× → 1× (énergie du serveur en attente) **[C]** | ESLint `no-await-in-loop`, GSF async |
| 16 | Réseau | **Appels HTTP sortants dans une boucle** (pas de batch endpoint) | tous | réseau, CPU | ×N **[C]** | RWEB_0021, GCI502 (Android) |
| 17 | Réseau | **Client HTTP créé à chaque requête** (pas de keep-alive : `requests.get`, `new HttpClient()`) | Py, C#, Go, JS | CPU (TLS), réseau | Handshake TLS évité ; socket exhaustion en .NET **[C]** | ECO-PY-10, CA2000 (**à vérifier**), go `bodyclose` |
| 18 | Réseau | **Polling** (setInterval + fetch, `while True: sleep`) au lieu de push (SSE, WebSocket, webhook) | JS, Py, Go | réseau, CPU client et serveur | Requêtes inutiles quand rien ne change, souvent > 90 % **[E]** | eco-review C1, Cruz « Push over Poll », GCI536, ECO-PY-11 |
| 19 | Réseau | **Polling sans `document.visibilityState`** | JS | réseau, CPU | Arrêt onglet masqué **[C]** | **GCI536** 🚀 |
| 20 | Réseau | **Over-fetching d'API** (renvoyer l'objet entier, pas de projection ni de champs) | tous | réseau, sérialisation | Proportionnel aux octets **[C]** | RWEB_0017, GSF « Reduce transmitted data » |
| 21 | Réseau | **Pas de compression HTTP** (gzip/brotli absent du serveur ou middleware) | config Express, Flask, Spring, ASP.NET, nginx | réseau | Texte −60 à −80 % (**[E]**, à mesurer sur notre corpus) | RGESN 6.3, RWEB_0076, GSF « Enable text compression », Lighthouse `uses-text-compression` |
| 22 | Réseau | **Pas de `Cache-Control`/ETag** sur les statiques et les réponses GET stables | config | réseau, CPU | Visites répétées : 0 octet (304 ou cache) **[C]** | RGESN 6.2, RWEB_0074/0075, eco-review C3 |
| 23 | Réseau | **Retry sans backoff** (boucle serrée sur erreur) | tous | réseau, CPU | **[E]** | Cruz « Dynamic Retry Delay », RWEB_0026 |
| 24 | Réseau | **Requêtes à chaque frappe** sans debounce | JS | réseau, serveur | ÷ (frappes / requête) ≈ ÷5-10 **[E]** | RGESN 4.9, RWEB_0014 |
| 25 | Réseau | **Sérialisation verbeuse** (JSON pretty-print en prod, XML, champs nuls) | tous | réseau, CPU | **[E]** | eco-review C6 |
| 26 | Front | **Import complet d'une librairie** (`import _ from 'lodash'`, moment) | JS/TS | réseau, CPU parse | Dizaines à centaines de Ko **[C]** | **GCI9**, RWEB_0015, lodash/import-scope |
| 27 | Front | **Pas de code splitting / lazy route** | JS/TS | réseau, CPU | **[E]** | RGESN 6.5, Lighthouse `unused-javascript` |
| 28 | Front | **Images non optimisées** (PNG/JPEG au lieu de WebP/AVIF) | HTML, JSX | réseau | WebP : **−25 à −34 % vs JPEG, −26 % vs PNG [M]** (<https://developers.google.com/speed/webp>) | **GCI31**, RGESN 5.1/5.2, RWEB_0049 |
| 29 | Front | **Images non dimensionnées** (`srcset` absent, image 4000 px affichée en 400 px) | HTML, JSX | réseau, décodage | Jusqu'à ÷100 en pixels **[C]** | RGESN 6.4, RWEB_0048 |
| 30 | Front | **Pas de `loading="lazy"`** hors écran | HTML, JSX | réseau | **[E]** | RWEB_0051, GSF « Defer offscreen images » |
| 31 | Front | **Autoplay vidéo ou audio** | HTML, JSX | réseau, CPU, GPU | **[E]** | **GCI36**, RGESN 4.1, RWEB_0106 |
| 32 | Front | **Défilement infini** | JS | réseau, mém | **[E]** | RGESN 4.2, RWEB_0013 |
| 33 | Front | **Accès DOM répétés et reflows en boucle** (lecture et écriture de layout alternées) | JS | CPU client | **[E]** | **GCI11, GCI12**, RWEB_0044/0052/0057 |
| 34 | Front | **Listeners non retirés, timers non nettoyés** (fuites mémoire SPA) | JS/TS | mém, CPU | **[E]** | eslint-plugin-green, React `useEffect` cleanup |
| 35 | Front | **Re-renders React inutiles** (objets ou fonctions inline en props, pas de memo) | JSX | CPU client | **[E]** | react-perf |
| 36 | Front | **Polices web multiples non subsettées** | CSS | réseau | **[E]** | RGESN 4.8, RWEB_0032, eco-review C9 |
| 37 | Front | **Scripts tiers et trackers excessifs** | HTML | réseau, CPU | **[E]** | RWEB_0111, eco-review C8, Lighthouse `third-party-summary` |
| 38 | Front | **GIF animés** au lieu de vidéo ou CSS | HTML | réseau | **[E]** | RWEB_0099, GSF « Deprecate GIFs » |
| 39 | Front | **Pas de minification ni de build de prod** (dev bundle servi) | config | réseau, CPU | **[E]** | RWEB_0077 |
| 40 | Front | **Animations CSS/JS permanentes** | CSS, JS | CPU, GPU | **[E]** | GCI29, RWEB_0009 |
| 41 | CPU/Algo | **Concaténation de chaînes en boucle** | Java, C#, Py, PHP, Go, JS | CPU, mém | O(n²) → O(n) **[C]** | GCI75 (C#), GCI105 (Py), PMD UseStringBufferForStringAppends, SpotBugs SBSC, ECO-PY-07 |
| 42 | CPU/Algo | **Recherche dans une liste** au lieu d'un set ou dict (`in list` en boucle, `includes` en boucle) | tous | CPU | O(n·m) → O(n) **[C]** | unicorn `prefer-set-has`, ECO-PY-08, PLR6201 |
| 43 | CPU/Algo | **Boucles imbriquées pour une jointure** en mémoire (au lieu d'un index par dict) | tous | CPU | O(n²) → O(n) **[C]** | taxonomie C7 (la cause la plus fréquente, 822/3 000) |
| 44 | CPU/Algo | **Regex compilée en boucle** | Java, Py, Go, C#, JS | CPU | Coût de compilation × N **[C]** | **GCI77**, SpotBugs IIL_PATTERN_COMPILE_IN_LOOP, staticcheck **SA6000**, CA1870/1874 |
| 45 | CPU/Algo | **Invariant recalculé dans la condition de boucle** (`size()`, `count()`, `len()`) | Java, PHP, C#, JS | CPU | **[C]** (surtout PHP `count()`) | **GCI3, GCI69** |
| 46 | CPU/Algo | **Pandas `iterrows` / `apply(axis=1)`** au lieu de vectoriser | Py | CPU | ×10-×100 (« un à deux ordres de grandeur », sans benchmark) **[E]** | GCI107, ECO-PY-06 |
| 47 | CPU/Algo | **Matérialisation inutile** (`list(...)` avant itération, `sorted(x)[0]`, `sum(lists, [])`) | Py, JS, C# | mém, CPU | `sum(lists)` O(n²) **[C]** | PERF101, FURB192, **RUF017**, RUF015, CA1851, taxonomie C6.S3 |
| 48 | CPU/Algo | **Exceptions comme flot de contrôle**, try/except en boucle chaude | Py, Java, C# | CPU | **[E]** | GCI109, PERF203, GCI98 |
| 49 | CPU/Algo | **Interpolation de logs** sans lazy (`f-string` dans `logger.debug`) et **logs debug en prod** | tous | CPU, I/O, stockage | **[E]** | **GCI111**, CA1848/CA1873, RWEB_0087, eco-review A6, Cruz « Suppress Logs » |
| 50 | CPU/Algo | **Recalcul sans mémoïsation** / cache non borné (`lru_cache()` sans maxsize) | Py, JS | CPU / mém | **[C]** | GCI89 (cache non borné), taxonomie C8 |
| 51 | CPU/Algo | **Sérialisation JSON répétée**, options recréées (`new JsonSerializerOptions()` par appel) | C#, JS, Py | CPU | **[E]** | **CA1869** |
| 52 | CPU/Algo | **Copies de grosses structures** (passage par valeur en Go, `rangeValCopy`) | Go, C#, Rust | CPU, mém | **[C]** | go-critic hugeParam/rangeValCopy, GCI81 |
| 53 | CPU/Algo | **Slices ou listes non préallouées** en boucle d'append | Go, Java, C# | CPU, mém | Réallocations O(log n) évitées **[C]** | golangci `prealloc`, GCI32, PMD InsufficientStringBufferDeclaration |
| 54 | I/O | **Lecture complète d'un fichier** au lieu d'un streaming (`read()`, `readFileSync` de gros fichiers, `readlines`) | Py, JS, Java | mém | Mémoire O(taille) → O(buffer) **[C]** | ECO-PY-05, FURB129, GCI28 |
| 55 | I/O | **I/O synchrone dans un handler async** (`fs.readFileSync` en Express, `requests` en FastAPI async) | JS, Py | latence, threads | **[E]** | RWEB_0086, CA1849 |
| 56 | I/O | **Ressources non fermées** (streams, connexions, `http.Response.Body`) | Java, Go, C#, Py | mém, descripteurs | Fuites **[C]** | **GCI79**, go `bodyclose`, `sqlclosecheck`, GCI88 |
| 57 | I/O | **Pandas : lecture de colonnes inutiles et format CSV** au lieu de Parquet | Py | I/O, CPU | **[E]** | **GCI96, GCI99, GCI203** |
| 58 | Archi | **Travail lourd synchrone dans la requête** (envoi d'emails, génération PDF) au lieu d'une file | tous | latence, dimensionnement | **[E]** | RWEB_0007, eco-review A1, SUS03-BP01, GSF « Queue non-urgent processing » |
| 59 | Archi | **Cron serré ou job répétitif inutile** (toutes les minutes sans changement) | tous | CPU | **[E]** | eco-review A3, RGESN 8.10 |
| 60 | Archi | **Dépendances lourdes pour un besoin trivial** (moment, lodash entier, librairie de formatage de nombres) | JS, Py | réseau, mém | **[E]** | GCI535 (`Intl.NumberFormat`), RWEB_0015 |
| 61 | Archi | **Images Docker obèses**, build de dev en prod | Dockerfile | stockage, réseau | **[E]** | eco-review I2 |
| 62 | Archi | **Absence de rendu statique ou SSR** pour des pages à fort trafic peu dynamiques | JS | CPU client et serveur | **[E]** | RWEB_0018, GSF « SSR for high-traffic pages » |

**Gains mesurés disponibles dans la littérature** (à citer tels quels) : réparations de energy smells Python, **médiane −24,9 %** d'énergie, 68,6 % de réparations utiles (DR. GREENS) ; médianes par catégorie C5 3 989 J, C6 3 670 J, C7 1 119 J sur des paires CodeNet (taxonomie 2026) ; auto-optimisation guidée par profil −87,1 % de temps et −90,8 % de mémoire (EffiLearner/EffiBench) ; désactiver le GC de Go donne 1,15× (temps et énergie) ; WebP −25 à −34 % vs JPEG. **Tout le reste du tableau, marqué [C] ou [E], doit être mesuré par notre dataset**, et c'est précisément sa valeur ajoutée.

### 6.3 Points de vigilance

1. **Ne jamais présenter un gain [E] comme mesuré.** Afficher dans le rapport du skill la source et la nature (mesuré, calculé ou estimé) de chaque chiffre.
2. **Le skill ne doit pas coûter plus qu'il ne rapporte** (Emami et al.) : scan déterministe d'abord, LLM seulement sur les constats prioritaires, sortie concise, sous-agent pour l'audit massif (idée d'AXES-AMELIORATION).
3. **Préservation du comportement** : chaque fix doit être validé par les tests existants ou des tests différentiels générés. Sinon, le fix est proposé et non appliqué.
4. **Valider les identifiants de référentiels** cités par le LLM contre la base (leçon skill-nr : un LLM invente des critères RGESN).
5. **Licences** : RWEB (contenu protégé, ne citer que les ID), creedengo (GPL, réutiliser la logique et les ID, pas le code), registre Semgrep (licence restrictive). GR491 (Etalab 2.0) et RGESN (publication publique) sont réutilisables avec attribution.
6. **Reproductibilité des mesures** : warmup, répétitions appariées, IC 95 %, machine documentée (CPU, OS, gouverneur), rejeu. Un audit montre que seules 39/102 tâches GSO restent valides en rejeu inter-machines.

---

## Sources principales (vérifiées en ligne le 2026-12-03)

- green-claude : <https://github.com/Institut-du-Numerique-Responsable/green-claude> · skill-nr : <https://github.com/Institut-du-Numerique-Responsable/skill-nr> · ISIT toolbox : <https://sustainableit-tools.isit-europe.org/en/tools/green-claude.html>
- CNaught : <https://github.com/CNaught-Inc/claude-code-plugins/tree/main/plugins/carbonlog> · <https://claudskills.com/skills/eco-review/SKILL.md>
- fullo GCS : <https://fullo.github.io/sustainable-code-skill-setup/> · melodic-software : <https://mcpmarket.com/tools/skills/green-software-assessment-optimization>
- DR. GREENS : <https://arxiv.org/abs/2611.23203> · Taxonomie energy smells : <https://arxiv.org/html/2604.04809v1> · EffiSkill : <https://arxiv.org/abs/2603.27850> · Emami et al. : <https://arxiv.org/abs/2610.32891>
- creedengo : <https://github.com/green-code-initiative/creedengo-rules-specifications/blob/main/RULES.md> · <https://github.com/green-code-initiative/creedengo-javascript> · <https://github.com/green-code-initiative/creedengo-csharp> · <https://github.com/green-code-initiative/creedengo-java> · <https://github.com/green-code-initiative/creedengo-python>
- RWEB : <https://rweb.greenit.fr/fr/fiches> · <https://github.com/cnumr/best-practices>
- RGESN 2024 : <https://ecoresponsable.numerique.gouv.fr/publications/referentiel-general-ecoconception/>
- GR491 : <https://gr491.isit-europe.org/>
- GSF : <https://patterns.greensoftware.foundation/development> · SCI ISO/IEC 21031:2024 <https://www.iso.org/standard/86612.html>
- W3C WSG : <https://www.w3.org/TR/web-sustainability-guidelines/>
- AWS SUS : <https://docs.aws.amazon.com/wellarchitected/latest/sustainability-pillar/software-and-architecture.html> · GCP : <https://docs.cloud.google.com/architecture/framework/sustainability/energy-efficient-software>
- Ruff : <https://docs.astral.sh/ruff/rules/> · Roslyn : <https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/performance-warnings> · PMD : <https://pmd.github.io/pmd/pmd_rules_java_performance.html> · SpotBugs : <https://spotbugs.readthedocs.io/en/latest/bugDescriptions.html> · staticcheck : <https://staticcheck.dev/docs/checks/> · go-critic : <https://go-critic.com/overview.html> · clippy : <https://clippy.rust-lang.org/> · ESLint SARIF : <https://www.npmjs.com/package/@microsoft/eslint-formatter-sarif> · sqlcheck : <https://arxiv.org/abs/2004.10232> · sqlfluff : <https://docs.sqlfluff.com/en/stable/reference/rules.html> · squawk : <https://github.com/sbdchd/squawk> · Semgrep Django perf : <https://github.com/semgrep/semgrep-rules/tree/develop/python/django/performance> · unicorn : <https://github.com/sindresorhus/eslint-plugin-unicorn>
- EcoIndex : <https://www.ecoindex.fr/comment-ca-marche/> · SWD v4 : <https://sustainablewebdesign.org/estimating-digital-emissions/> · CO2.js 1byte : <https://github.com/thegreenwebfoundation/co2.js/blob/main/src/1byte.js> · CCF : <https://www.cloudcarbonfootprint.org/docs/methodology> · CodeCarbon : <https://docs.codecarbon.io/latest/explanation/methodology/>
- RTE BE2024 : <https://assets.rte-france.com/analyse-et-donnees/2025-09/BE2024 - Principaux Résultats.pdf> · Ember global : <https://ember-energy.org/latest-insights/global-electricity-review-2025/global-electricity-trends/> · Ember UE : <https://ember-energy.org/latest-insights/european-electricity-review-2025/2024-at-a-glance/> · ADEME (via Projet Celsius) : <https://projetcelsius.com/blog/facteur-emission-electricite-france/>
- Mesure : Scaphandre <https://github.com/hubblo-org/scaphandre> · driver RAPL Windows <https://github.com/hubblo-org/windows-rapl-driver> · JoularJX <https://joular.github.io/joularjx/guide/supported_platforms.html> · PowerJoular <https://github.com/joular/powerjoular> · GMT <https://github.com/green-coding-solutions/green-metrics-tool> · Kepler <https://cncf.io/blog/2026/06/30/kepler-re-architected-improved-power-accuracy-and-a-community-call-to-action> · Boavizta <https://github.com/Boavizta/boaviztapi> · E3/powercfg <https://devblogs.microsoft.com/sustainable-software/measuring-your-application-power-and-carbon-impact-part-1/>
- Datasets : PIE <https://arxiv.org/abs/2302.07867> · ECCO <https://arxiv.org/abs/2407.14044> · EffiBench <https://arxiv.org/abs/2402.02037> · EffiBench-X <https://arxiv.org/abs/2505.13004> · EvalPerf <https://evalplus.github.io/evalperf.html> · EffiLearner <https://arxiv.org/abs/2405.15189> · GSO <https://arxiv.org/abs/2505.23671> · SWE-Perf <https://swe-perf.github.io> · Pereira 2021 <https://web.fe.up.pt/~jacome/downloads/SCP21.pdf> · « Not easy being green » <https://arxiv.org/html/2410.05460v4> · Cruz & Abreu <https://tqrg.github.io/energy-patterns/> · Islam et al. <https://arxiv.org/abs/2505.20324> · Apsan et al. <https://arxiv.org/abs/2509.10099> · Cursaru & Duits <https://arxiv.org/abs/2405.03616>
- WebP : <https://developers.google.com/speed/webp>
