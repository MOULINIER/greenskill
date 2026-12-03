<img src="assets/icon.svg" width="64" height="64" alt="">

# GreenSkill - `/greenskill-analyser`

**Défi GreenSkill, Nuit de l'Info 2026 (hub IUT de Villetaneuse / USPN).** Un skill Claude qui détecte,
corrige **et mesure** le code qui surconsomme CPU, mémoire, E/S, réseau ou base de données, avec 15 types de sources évalués.
Il se déclenche sur « réduis la consommation de … », « éco-conception », « audit énergétique »… ou via
`/greenskill-analyser`.

> Page de résultats (visuelle) : [`docs/results.html`](docs/results.html).
>
> Principe : **déterministe d'abord, LLM ensuite, mesure toujours.** Un scanner sans dépendance trouve les
> motifs en millisecondes ; le LLM ne lit que les zones signalées (moins de tokens, c'est aussi de la sobriété)
> et traite ce que le scanner ne voit pas ; chaque correction est vérifiée (sortie identique) et mesurée.

## Les chiffres

| | Résultat |
|---|---|
| Scanner `greenscan` sur le dataset (187 défauts attendus sur les paires règle/langage implémentées) | **précision 100 %, rappel 92,0 %, F1 95,8 %** |
| Pièges à faux positifs (code qui *ressemble* à un défaut mais n'en est pas un) | **0 / 48 déclenchés** |
| Validation externe : fichiers pièges de l'INR (`skill-nr`), jamais vus | **8/11 défauts « ressources » détectés, 0 faux positif**, en 111 ms ([détail](eval/results/external_skillnr.md)) |
| Corpus réel jamais vu : 12 dépôts Nuit de l'Info 2018-2026 (37 300 LOC, 278 findings) | v1.0, mesure à l'aveugle : précision stricte **54 %** (IC95 38-69 %), motif réel présent **72 %** sur 60 findings étiquetés. v1.1 : **62,5 %** (20 VP, 12 FP, 271 findings) sur les mêmes étiquettes, mais ces étiquettes ont guidé les corrections : ce n'est plus une mesure à l'aveugle ([détail](eval/results/heldout_precision.md)) |
| Défauts semés dans les 3 applis « sujet national » | 18/20 statiques trouvés par le scanner, le reste relève de la revue LLM guidée |
| A/B Claude Sonnet, 22 essais mesurés, 3 applis | Musée : **68 % des défauts corrigés avec GreenSkill vs 39 % sans skill et 32 % avec green-claude, 0 régression** (1/2 pour chacune des deux autres). Sur l'ensemble : parité avec Sonnet seul ([détail](#ab-honnête--claude-avec-et-sans-skill)) |
| Coût en tokens contre gain | Projet open source réel (musee-2046, 2026) : 178 k tokens, 0,11 $, gain faible annoncé comme tel. Banc d'essai Musée : 0,30 $ pour ≈ 1,7 Mo et ≈ 600 requêtes SQL économisés par visite, remboursé en ≈ 10 à 5 000 visites ([détail](#coût-en-tokens-contre-gain-obtenu)) |

### Banc d'essai : 3 applis du sujet national à défauts semés (sortie identique, checksum vérifié)

Nous avons volontairement semé 14 défauts réalistes dans chaque appli, pour savoir exactement ce qu'il y a à trouver.
Ce tableau compare l'appli piégée à la solution de référence : c'est le **gain maximal atteignable**, pas une
performance du skill. Ce que l'agent en récupère est mesuré par l'A/B plus bas.

| Appli (stack) | Requêtes SQL | Réseau | CPU serveur |
|---|---|---|---|
| **Musée 2046** (Node/Express) | 31 852 → 852 (**÷37**) | 129 Mo → 6,6 Mo (**−95 %**), appels IA 250 → 8 | parcours 13,5 s → 3,2 s |
| **Explorateur Namib 121** (Python) | 1 041 → 54 (**−95 %**) | HTTP sortants 1 000 → 13 (**−99 %**), octets −86 % | 5,6 s → 0,17 s (**÷33**) |
| **SurfTrack** (C# / ASP.NET / EF Core) | 32 997 → 408 (**÷81**) | HTTP 240 → 1 | 39,5 s → 1,7 s (**÷24**), pic mémoire 180 → 97 Mo |

### Micro-cas mesurés (extraits, même résultat avant/après)

| Correction | Langage | Accélération |
|---|---|---|
| Récursion sans mémoïsation | Python | ×1 442 |
| Relecture de config dans une boucle | Python | ×773 |
| Spread `[...acc, x]` → `push` | JS | ×473 |
| Recherche linéaire → `HashSet` | Java | ×203 |
| Concaténation en boucle → `StringBuilder` (exemple de l'énoncé) | C# | ×225 |
| `lst + [x]` → `append` | Python | ×157 |
| Insertions SQL hors transaction | Python / Node | ×87 / ×102 |
| Appels HTTP unitaires → lot | Python | ×37 |
| `Intl` recréé dans la boucle | JS | ×50 |

Valeurs à la plus grande taille mesurée. Campagne complète et propre, 5 exécutions par variante, 3 tailles par cas,
**sortie identique sur toutes les mesures** : [Python](bench/results/micro_python.md),
[JavaScript](bench/results/micro_javascript.md), [TypeScript](bench/results/micro_typescript.md),
[Java](bench/results/micro_java.md), [Go](bench/results/micro_go.md), [C#](bench/results/micro_csharp.md). Énergie et CO2 estimés via un
modèle sourcé (21,7 / 213 / 473 gCO2e/kWh pour la France, l'UE et le monde, RTE et Ember), à ±50 % :
[`docs/energy-model.md`](docs/energy-model.md). Métrique mémoire (`bench/process_metrics.py`) : pic commit
(`peak_commit_mb`, Job Object) sous Windows, pic RSS (`peak_rss_mb`, `getrusage`) sous Linux et macOS.

**Mythes démontés et documentés** (le skill ne les « corrige » pas) : `+=` sur les chaînes en V8 et en PHP,
lecture en streaming plus lente que la lecture complète (CPython et Node), `structuredClone` plus lent que la
copie JSON. Le streaming n'apporte qu'une mémoire bornée : la base de connaissances le nuance.

## A/B honnête : Claude avec et sans skill

Même consigne (« Réduis la consommation de ressources de ce projet… »), Claude Sonnet en mode headless,
40 tours max, bac à sable isolé (`--setting-sources project`, aucun skill utilisateur ne fuit). Score =
défauts semés corrigés (vérité terrain) et gains mesurés par le scénario de chaque appli, **à checksum
identique** (sinon : régression). Harnais : [`eval/llm_ab/`](eval/llm_ab), résultats : [`eval/results/llm_ab.md`](eval/results/llm_ab.md).

| Défauts corrigés | Musée (Node) | Explorateur (Python) | SurfTrack (C#) | Total | Régressions |
|---|---:|---:|---:|---:|---:|
| Sonnet seul | 39 % | 71 % | 71 % | 62 % | 1/7 |
| + green-claude (INR) | 32 % | 82 % | 64 % | 60 % | 1/6 |
| + GreenSkill v1 | 64 % | 57 % | 0 % | 41 % | 1/3 |
| + **GreenSkill v1.1** | **68 %** | 71 % | 43 % | 61 % | 1/6 |

Ce que nous en retenons, sans enjoliver :
- **Sonnet seul est déjà fort** sur ces applis ; le skill ne « rend pas intelligent », il structure.
  Le gain net est sur la plus grosse appli (Musée, 14 défauts, front + back + IA) : ×1,7 défauts corrigés et
  aucune casse, là où les deux autres conditions cassent le parcours une fois sur deux.
- **La v1 était trop prudente** : elle *proposait* au lieu d'appliquer les regroupements d'appels HTTP/SQL
  (le plus gros gain). La v1.1 corrige la consigne de façon générique (aucune mention des applis). Elle a été
  écrite **après** avoir vu le premier tour sur ces mêmes applis : c'est un réglage sur le jeu de dev, à
  confirmer sur d'autres projets.
- Les 2 « régressions » GreenSkill sur SurfTrack viennent de l'activation de la **compression HTTP** : le
  scénario vérifie que les octets comptés côté serveur égalent ceux reçus côté client, ce que la compression
  rompt. Nous n'avons pas modifié l'oracle après coup ; elles restent comptées comme échecs.
- Incident de harnais : un agent testé a lancé `taskkill` sur **tous** les `python.exe` de la machine, tuant
  le runner. Les bacs terminés ont été re-scorés sans nouvel appel LLM ([`rescore.py`](eval/llm_ab/rescore.py)).
- Le hook « garde vert » ne se déclenchait qu'en mode plugin : pendant l'A/B (skill installé dans le projet),
  il était inactif. C'est corrigé depuis (greenscan 1.1.0) ; les consignes du skill, elles, sont inchangées.

## Coût en tokens contre gain obtenu

Détail, calculs et sources : [`eval/results/oss_token_vs_gain.md`](eval/results/oss_token_vs_gain.md).

**Sur un projet open source réel**, [`Middl-War-s/musee-2046`](https://github.com/Middl-War-s/musee-2046)
(Nuit de l'Info 2026, React/TS, jamais utilisé pour écrire le skill) : GreenSkill v1.1 a fait **8 appels,
178 k tokens (dont 158 k lus en cache, 2,5 k générés), 0,11 $, 44 s**. Il a détecté 14 points, corrigé 3 recherches
linéaires en boucle, écarté le reste avec une raison (faux positif, animation ponctuelle, image déjà en WebP dont
la réduction changerait le rendu) et annoncé lui-même un **gain faible, non mesuré**. Score C 63,1 → C 69,7.
Cet essai ne se rembourse pas : sur un front déjà sobre, il ne faut pas lancer d'optimisation par LLM.

**Sur le banc d'essai Musée** (Node/SQLite, 14 défauts semés) : 0,30 $ et 449 k tokens par essai pour
≈ 1,7 Mo de réponses HTTP et ≈ 600 requêtes SQL économisées **par visite**.

| | Énergie de l'inférence | Économie réseau par visite | Visites pour rembourser |
|---|---:|---:|---:|
| musee-2046 (open source) | 0,25 à 35 Wh | ≈ 0 | jamais |
| Musée, banc d'essai | 1,2 à 130 Wh | 0,03 à 0,10 Wh | ≈ 10 à 5 000 |

Bornes publiées : 0,24 à 4,3 Wh par appel de modèle et 0,0001 à 0,002 Wh par token généré (Google 2025,
Epoch AI 2025, arXiv 2509.20241 ; rien n'est publié pour Claude), 0,017 à 0,06 kWh/Go pour le réseau
(Scope3, Aslan et al.). Le CPU serveur et la base de données économisés ne sont pas comptés.
Un passage coûte de l'ordre de 0,1 à 0,3 $ et 1 à 100 Wh : rentable dès quelques milliers de visites
sur un chemin chaud réseau ou BDD, jamais sur un code déjà sobre. Le scanner, gratuit en tokens, permet de le
savoir avant d'appeler le LLM. Limite : un seul essai sur projet open source réel ; la campagne
multi-projets est outillée ([`run_oss.py`](eval/llm_ab/run_oss.py)) mais pas lancée.

## Ce qu'il y a dans le dépôt

| Dossier | Contenu |
|---|---|
| [`.claude/skills/greenskill-analyser/`](.claude/skills/greenskill-analyser/SKILL.md) | **Le livrable** : `SKILL.md` (protocole en 7 étapes), `references/` (61 fiches règles chargées à la demande, check-list LLM, protocole de correction prouvée, mesure, rapport), `scripts/greenscan` (scanner), `scripts/greenbench.py` (preuve avant/après) |
| [`docs/research/state-of-the-art.md`](docs/research/state-of-the-art.md) | État de l'art : green-claude et skill-nr (INR), CNaught, DR. GREENS, creedengo, RGESN, 115 bonnes pratiques, linters, outils de mesure, datasets académiques |
| [`kb/`](kb/README.md) | Base de connaissances : 61 règles, 315 paires d'exemples, chacune mappée sur creedengo, RGESN 2024, les 115 bonnes pratiques et les linters existants (Ruff, ESLint, Roslyn CA18xx…) |
| [`dataset/`](dataset) | 134 paires bad/good (dont 88 exécutables avec test différentiel), 48 pièges, 3 applis complètes avec 42 défauts semés + vérité terrain + solution |
| [`bench/`](bench) | Harnais multi-runtime (Python, Node, Java, .NET, Go, C, C++, Rust), CPU et mémoire (pic commit via Job Object sous Windows, pic RSS via `getrusage` sous Linux/macOS), modèle énergie/CO2 |
| [`eval/`](eval) | Précision/rappel du scanner, corpus réel tenu à l'écart, A/B headless sans skill / green-claude / GreenSkill |
| `hooks/`, `.claude-plugin/`, `.github/workflows/` | Hook « garde vert » (scan après chaque édition), packaging plugin, CI avec rapport SARIF |

## Le scanner `greenscan`

Python 3.10+, **bibliothèque standard uniquement**. Le scanner traite le Python, JS, TS, Java, C#, Go, C,
C++, Rust, PHP, SQL, HTML, CSS, Dockerfile et les assets. Le lexer ignore commentaires et chaînes, puis
le scanner utilise la portée (boucles, types inférés) pour déterminer le niveau de confiance.

Les fichiers `.h` sont analysés en C++ si le début du fichier contient un marqueur C++ hors commentaires
et chaînes. Les dossiers de compilation CMake usuels sont ignorés lors du parcours. Les sources tierces
dans `third_party` et `external` peuvent être filtrées avec `--exclude`.

Il calcule aussi la **couverture** réelle du code dans la portée analysée : si des langages non supportés
représentent plus de 50 % des LOC de code, le score est marqué *non représentatif* au lieu d'afficher une
note trompeuse, et la revue LLM guidée (`references/llm-checklist.md`, avec une section **natif et temps
réel** pour C, C++, Rust, moteurs de jeu et embarqué) prend le relais sur ces fichiers.

```sh
# Via le lanceur multiplateforme (Linux, macOS, Git Bash Windows) :
sh .claude/skills/greenskill-analyser/scripts/run.sh greenscan.py src/                 # rapport texte + score A-G
sh .claude/skills/greenskill-analyser/scripts/run.sh greenscan.py --format brief src/  # une ligne par finding, pour le LLM
sh .claude/skills/greenskill-analyser/scripts/run.sh greenscan.py --format sarif -o gs.sarif .   # GitHub code scanning
sh .claude/skills/greenskill-analyser/scripts/run.sh greenscan.py --changed main       # revue de PR : seulement le nouveau
sh .claude/skills/greenskill-analyser/scripts/run.sh greenscan.py --explain GS101      # fiche règle
```

Il est aussi possible d'appeler directement `python3 .claude/skills/greenskill-analyser/scripts/greenscan.py ...`
(ou `py -3` sous Windows PowerShell).

## Installation

- **Claude Code (ce dépôt)** : le skill est déjà dans `.claude/skills/`, il suffit d'ouvrir le projet.
- **Claude Code (autre projet)** : `/plugin marketplace add MOULINIER/greenskill` puis `/plugin install greenskill@greenskill`.
- **claude.ai** : téléverser [`dist/greenskill-analyser.zip`](dist/greenskill-analyser.zip) (263 Ko) dans
  *Paramètres → Capacités → Skills*. Pour le reconstruire : `python3 tools/package_skill.py` (`py -3` sous Windows).
- Python 3.10 ou plus est nécessaire pour le scanner.

## Reproduire

Les scripts du dépôt (`tools/`, `eval/`, `bench/`) requièrent **Python 3.11+** (`tomllib`, bibliothèque standard
uniquement). Sous Windows PowerShell, remplacer `python3` par `py -3`.

```sh
python3 tools/validate_dataset.py                       # 185 éléments, 0 erreur
python3 -m unittest discover -s tests/scanner           # tests du scanner
python3 eval/scanner_eval.py                            # précision / rappel -> eval/results/scanner_eval.md
python3 bench/run.py --runs 5                           # micro-cas -> bench/results/latest.md
python3 bench/apps.py                                   # scénarios des 3 applis
python3 eval/llm_ab/run_ab.py --reps 1 --model sonnet   # A/B (consomme des tokens)
```

## Positionnement

Le concurrent direct, `green-claude` (INR), détecte par expressions régulières mais ne corrige rien et ne
mesure rien. GreenSkill ajoute un scanner contextuel évalué (précision et rappel publiés, pièges à faux
positifs), une correction vérifiée par test différentiel, une mesure avant/après et un dataset multi-langages
mesuré, qui n'existait pas pour le web et le backend. Décisions et arbitrages : [`docs/decisions.md`](docs/decisions.md).

Code tiers : les dépôts du corpus réel et green-claude ne sont pas versionnés (seuls les manifestes le sont).
