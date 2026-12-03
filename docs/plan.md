# GreenSkill - Plan d'implémentation (v1, à revoir par l'advisor)

## Contexte
- Défi GreenSkill (Nuit de l'Info 2026, hub IUT Villetaneuse, sponsor Salvia Développement) : skill(s) Claude
  qui **détectent et corrigent** les structures de code surconsommatrices (CPU, mémoire, E/S, réseau…),
  activé par « réduis la consommation de … » ou `/greenskill-analyser`, applicable au code du sujet national.
- Sujet national 2026 = 3 sujets au choix : (1) Musée des réussites de l'Humanité 2006-2046 (nouveau),
  (2) Assistance numérique d'un explorateur en conditions extrêmes (2018 : cockpit, télémétrie capteurs,
  alertes, check-lists, envoi au QG), (3) Suivi de l'activité des surfeurs (2020 : collecte de sessions,
  agrégation météo/houle, visualisation/export pour Surfrider). → essentiellement des **applis web**
  (front JS/TS, back Node/Python/Java/C#/PHP, SQL), avec polling, appels d'API externes, exports, images.
- Existant : `green-claude` (Institut du Numérique Responsable) = gros catalogue de règles en Markdown
  (RGESN/GR491). Notre différenciation : **mesurer au lieu d'affirmer**.

## Thèse / différenciation (le pitch)
1. **Déterministe d'abord, LLM ensuite** : un scanner multi-langages zéro-dépendance (AST Python, lexer
   + arbre de blocs pour les langages à accolades, SQL/HTML/CSS/Dockerfile) trouve les candidats en ms ;
   Claude ne lit que les zones signalées (sobriété en tokens = éco-conception de l'IA elle-même) puis
   traite ce que le statique ne voit pas (architecture, cache, polling, pagination).
2. **Correction prouvée** : chaque correction est validée par test différentiel (même checksum avant/après)
   et mesurée (temps noyau, CPU, RSS) → énergie (J) et gCO2e via un modèle documenté et sourcé.
3. **Base de connaissances unique** (`kb/*.toml`, ~55 concepts × langages) mappée sur creedengo, RGESN 2024,
   115 bonnes pratiques, avec cas mesuré de référence pour chaque règle → génère références du skill,
   métadonnées SARIF et doc.
4. **Dataset étiqueté** : ~120 paires bad/good exécutables (Python, JS, TS, Java, C#, Go, Rust + PHP/SQL/HTML/
   CSS/Dockerfile statiques), ~40 pièges anti-faux-positifs, 3 applis réalistes « sujet national » avec
   défauts semés et vérité terrain.
5. **Évaluation chiffrée** : précision/rappel du scanner par règle/langage ; A/B LLM headless
   (`claude -p`) : sans skill vs green-claude vs GreenSkill sur les 3 applis → défauts corrigés,
   non-régression, gain mesuré, tokens consommés.
6. **Intégration au cycle de dev** : hook PostToolUse « garde vert » (Claude se corrige pendant qu'il code),
   mode `--changed`/`--baseline` pour les revues de PR, SARIF pour GitHub code scanning (workflow CI),
   packaging plugin Claude Code + zip pour claude.ai.

## Workstreams (agents)
| WS | Contenu | Agent | Dépend de |
|---|---|---|---|
| R | État de l'art (`docs/research/state-of-the-art.md`) | Opus | - (en cours) |
| A | Scanner `greenscan` (moteur, lexers, règles statiques, formats text/json/sarif/md/html, score, baseline, changed, suppression, adapters externes) | **Opus** | contrats |
| B | KB `kb/rules/*.toml` + `kb/libs/heavy-deps.toml` + `tools/build_kb.py` (→ references md, rules.json) | Sol high | R, contrats |
| C1 | Micro-cas Python + SQL (sqlite) + pièges | Sol medium | contrats |
| C2 | Micro-cas JavaScript/TypeScript + HTML/CSS/Dockerfile + pièges | Sol medium | contrats |
| C3 | Micro-cas Java + C# + pièges | Sol medium | contrats |
| C4 | Micro-cas Go + Rust + PHP + pièges | Sol medium | contrats |
| D | Harnais bench multi-runtime + modèle énergie/CO2 (`bench/`, `docs/energy-model.md`) + script `greenbench` copié dans skill mesurer | Sol high | contrats, R (facteurs) |
| E1 | Appli « Musée » (Node HTTP + `node:sqlite` + front HTML/JS) avec ~15 défauts semés | Sol high | contrats |
| E2 | Appli « Explorateur » (Python stdlib : serveur télémétrie + capteurs simulés + sqlite) ~15 défauts | Sol high | contrats |
| E3 | Appli « Surf » (C# minimal API .NET 10 ou Java JDK HttpServer) ~15 défauts | Sol high | contrats |
| F | Skills `greenskill-analyser` + `greenskill-mesurer` (SKILL.md, workflow, protocole de correction prouvée, références méthodo, hook garde-vert, workflow CI, plugin.json, zip) | **Opus** | A (CLI), B |
| G | Évaluation : `eval/scanner_eval.py` (P/R/F1, FP sur pièges, par règle/langage) + `eval/llm_ab/` (A/B headless) | Sol high | A, C, E |
| H | Rapport final : README chiffré, artifact dashboard, slides de pitch | orchestrateur | tout |

Règles de cohabitation : dossiers disjoints (cf. contrats §0), pas de commit par les agents (l'orchestrateur
commite), décisions consignées dans `docs/decisions.md`.

## Séquencement
1. (fait) contrats ; (en cours) recherche.
2. Revue du plan par advisor Opus → v2.
3. Lancement parallèle : A, C1-C4, D, E1-E3 ; B dès que R termine ; F dès que A a figé la CLI.
4. Intégration : scanner sur dataset → itérations précision/rappel (A ↔ G) ; bench sur dataset (D).
5. A/B LLM (G) sur les 3 applis ; démonstration avant/après.
6. Rapport + dashboard + README + packaging.

## Critères de succès chiffrés (cibles)
- Scanner : rappel ≥ 90 %, précision ≥ 90 % sur le dataset ; 0 FP sur ≥ 90 % des pièges ; < 2 s / 20 kLOC.
- Bench : 100 % des cas exécutables avec checksum identique ; gain médian publié par règle.
- A/B : GreenSkill corrige ≥ 2× plus de défauts semés que sans skill, 100 % non-régression, et moins de
  tokens que green-claude pour un résultat supérieur.
