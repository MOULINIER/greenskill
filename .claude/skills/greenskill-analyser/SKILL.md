---
name: greenskill-analyser
description: "Éco-conception / green code : détecte, corrige et mesure le code qui surconsomme CPU, mémoire, E/S, réseau ou BDD (N+1 SQL/API, boucles coûteuses, polling, sur-transfert, cache absent, front lourd) dans tout langage (Python, JS/TS, Java, C#, Go, PHP, SQL, HTML/CSS…). Scanner déterministe, correction vérifiée, gain mesuré. À utiliser dès qu'on demande de réduire la consommation (« réduis la consommation de… »), éco-conception, sobriété numérique, code vert, optimiser CPU/mémoire/énergie, audit énergétique, revue de PR. EN: reduce energy/CPU/memory usage, make code greener, green or sustainable code audit."
argument-hint: "[fichier|dossier|fonction] [--audit] [--changed [REF]]"
allowed-tools: Read Grep Glob Bash(sh *run.sh* greenscan.py *) Bash(py -3 *greenscan.py *) Bash(python3 *greenscan.py *) Bash(python *greenscan.py *)
hooks:
  PostToolUse:
    - matcher: "Edit|Write|MultiEdit"
      hooks:
        - type: command
          command: 'if [ -n "${CLAUDE_PLUGIN_ROOT}" ] && [ -f "${CLAUDE_PLUGIN_ROOT}/hooks/hooks.json" ]; then exit 0; fi; r=""; if [ -n "${CLAUDE_SKILL_DIR}" ] && [ -f "${CLAUDE_SKILL_DIR}/scripts/run.sh" ]; then r="${CLAUDE_SKILL_DIR}/scripts/run.sh"; elif [ -n "${CLAUDE_PLUGIN_ROOT}" ] && [ -f "${CLAUDE_PLUGIN_ROOT}/scripts/run.sh" ]; then r="${CLAUDE_PLUGIN_ROOT}/scripts/run.sh"; elif [ -n "${CLAUDE_PROJECT_DIR}" ] && [ -f "${CLAUDE_PROJECT_DIR}/.claude/skills/greenskill-analyser/scripts/run.sh" ]; then r="${CLAUDE_PROJECT_DIR}/.claude/skills/greenskill-analyser/scripts/run.sh"; elif [ -f ".claude/skills/greenskill-analyser/scripts/run.sh" ]; then r=".claude/skills/greenskill-analyser/scripts/run.sh"; fi; [ -n "$r" ] && sh "$r" greenscan.py --hook; exit 0'
          timeout: 10
---

# GreenSkill - réduire la consommation du code, preuves à l'appui

Principe : **déterministe d'abord, LLM ensuite, mesure toujours**. Le scanner trouve les motifs de façon
déterministe ; tu ne lis que les zones signalées (la sobriété en tokens fait partie de l'éco-conception) ;
tu traites ce que le scanner ne voit pas ; tu corriges sans changer le comportement et tu mesures.

Demande de l'utilisateur : $ARGUMENTS

`SKILL` = `${CLAUDE_SKILL_DIR}` (sur claude.ai : le dossier où tu as lu ce fichier).
Dans les fichiers `references/`, `$GS` désigne `SKILL/scripts` : écris toujours le chemin complet dans
les commandes (chaque appel Bash repart d'un shell neuf). Le shell est déjà à la racine du projet : pas de
`cd … &&`, pas de `mkdir`/`cp` enchaînés - une opération par appel (moins de demandes d'autorisation).

## 0. Portée et mode

- **Portée** = ce que l'utilisateur nomme (fonction, fichier, dossier, module) dans la demande ou la
  conversation. Une fonction : la localiser (`Grep "def nom|function nom|nom\s*\("`), scanner son
  fichier, ne lire que la fonction. Rien de précisé : tout le projet ; « mes changements », diff ou PR :
  `--changed [REF]`.
- **Mode** :
  - `$ARGUMENTS` vide (aucune demande explicite) ou « audit / analyse / sans modifier / `--audit` » →
    *audit seul* (étapes 0-4 puis rapport, aucune modification ni écriture dans `.greenskill/` ; préciser
    dans le rapport que le mode audit seul a été choisi par défaut, puis **terminer obligatoirement par la
    question de l'étape 7** : appliquer les corrections ?) ;
  - réponse « oui » (ou liste de numéros) à cette question → *corriger*, limité aux problèmes choisis : reprendre
    à l'étape 1 en mode corriger (baseline JSON), réutiliser le tri déjà fait (ne pas refaire 2-4), puis 5-7 ;
  - demande explicite (« réduis / optimise / corrige ») → *corriger* ;
  - `--changed` (diff ou PR) → *revue de diff* (seulement les nouveaux problèmes introduits).
- Dossier de travail : `.greenskill/` (créé par `--json-out` / `-o`). En mode *corriger* uniquement,
  écris-y un `.gitignore` contenant `*` : baseline, snapshots, copies « avant » et pilotes de mesure ne
  sont jamais versionnés.

## 1. Scanner (déterministe)

```bash
# Mode corriger : baseline JSON + sortie brief en un seul passage
sh "${CLAUDE_SKILL_DIR}/scripts/run.sh" greenscan.py <PORTÉE> --json-out .greenskill/baseline.json --format brief --top 40
```
- Mode *audit seul* : n'écris rien sur disque, lance sans `--json-out` (`greenscan.py <PORTÉE> --format brief --top 40`).
- `<PORTÉE>` = chemins (défaut `.`), ou `--changed [REF]`. Ajoute `--exclude` pour les dossiers
  générés / vendored / tests de charge s'ils polluent.
- Pas de `sh` (PowerShell) : `py -3 "${CLAUDE_SKILL_DIR}/scripts/greenscan.py" …` ; sinon `python3`, puis `python` (Python 3.10+).
- Fiche d'une règle (pourquoi, correction, quand ne pas corriger) : `greenscan.py --explain GS501`
  - préfère-la à la lecture d'un fichier entier de règles.
- **Couverture** : si la ligne `couverture :` indique des langages non couverts (ou un score non
  représentatif, < 50 %), dis-le explicitement dans le rapport et consacre l'étape 3 (revue IA) en priorité
  aux fichiers de ces langages. Scanner en échec : le dire et continuer avec l'étape 3 seule.

## 2. Lire seulement ce qui est signalé

Pour chaque finding retenu : `Read` avec `offset`/`limit` sur `[line-10, end_line+10]`, regroupé par
fichier. Ne lis jamais tout le dépôt ; un fichier entier seulement s'il fait moins de ~150 lignes ; ne
relis pas une zone déjà lue. Confirme ou infirme chaque finding en lisant le contexte (boucle réelle ?
N borné ? code mort ?).

## 3. Revue IA : ce que le scanner ne voit pas

Charge `references/llm-checklist.md` et applique-la **à la portée** en cherchant avec `Grep`/`Glob`
(motifs fournis) : N+1 à travers plusieurs fonctions, cache/TTL absent, polling au lieu de push,
télémétrie non groupée, sur-récupération et pagination, compression et en-têtes de cache, rétention des
données, sobriété des appels IA, images, stratégie de chargement ORM, complexité entre fonctions.
Repère d'abord les **chemins chauds** (handlers HTTP, boucles de rendu, tâches périodiques).

## 4. Trier

Priorité = **impact × confiance × chaleur** :
- impact : réseau/BDD (N+1, polling, sur-transfert) > algorithmique (O(n²)) > mémoire > micro-optimisation ;
- confiance : `high` du scanner ou défaut confirmé par lecture > `medium` > `low` ;
- chaleur : exécuté à chaque requête / en boucle / périodiquement > ponctuel (init, script, test).

Écarte avec une justification d'une ligne : chemin froid, N petit et borné, gain inférieur au bruit,
lisibilité dégradée, note « mythe » de la fiche. Les changements d'architecture (push, cache distribué,
pagination d'une API publique) sont **proposés**, pas appliqués, sauf accord explicite.

**Ne sois pas timide sur les gros gains.** Regrouper des appels (N requêtes HTTP/SQL → 1 lot, une
transaction), agréger en une passe, mettre en cache en mémoire du processus ou espacer un polling **ne sont
pas** des changements d'architecture : applique-les dès que le résultat observable final (réponses, données
persistées, accusés de réception, checksum) reste identique, vérifié par l'oracle. Un service interne ou
simulé du projet n'est pas une « API publique ». « Proposer sans appliquer » est réservé à ce qu'aucun oracle
ne peut vérifier ou à un changement visible par l'utilisateur. Traite **tous** les défauts réseau/BDD des
chemins chauds avant les micro-optimisations : ce sont eux qui pèsent ×10 à ×100.
Mode *audit seul* → passe directement à l'étape 7.

## 5. Corriger avec preuve

Charge `references/fix-protocol.md` et suis-le strictement :
1. oracle de comportement **avant** de modifier (tests existants > scénario de l'appli >
   `greenbench.py snapshot` d'un pilote de caractérisation) ;
2. une correction minimale à la fois, en suivant `references/languages/<langage>.md` et la fiche de la
   règle (`greenscan.py --explain GSxxx`, sinon son lien dans `references/rules-index.md`) - ne charge que
   le langage concerné (`html-css.md` pour HTML/CSS) ;
3. re-vérifie l'oracle : sortie différente → annule la correction ;
4. re-scanne : `greenscan.py <PORTÉE> --baseline .greenskill/baseline.json --format brief` → le finding a
   disparu et aucun nouveau n'apparaît.

Si un message `greenscan` arrive après une modification (hook « garde vert »), traite-le avant de continuer.

## 6. Mesurer (ne pas affirmer)

Charge `references/measure.md`. Mesure les 1 à 3 corrections les plus importantes avec
`greenbench.py py|cmd` (avant/après, sorties comparées) ; pour réseau/BDD, compte les requêtes.
Exprime le gain en **ratio à N donné** + énergie/CO₂ **estimés (±50 %)**. Sans mesure : « non mesuré ».
Minimum non négociable : si le projet a un scénario, un script de charge ou des tests, relance-le avant et
après et compte requêtes SQL / appels HTTP / octets (c'est rapide et c'est la preuve).

## 7. Rapporter

En mode *corriger*, calcule le score après : `greenscan.py <PORTÉE> --format json -o .greenskill/after.json`
(champ `score` : grade A-G, valeur et `representative`). Rédige le rapport selon `references/report-template.md` :
couverture du scanner (ne jamais afficher un grade nu si la couverture est < 50 %), tableau (problème, règle,
fichier:ligne, correction, gain mesuré ou « non mesuré »), score avant → après, recommandations non
appliquées, ce qui a été volontairement laissé et pourquoi. En français, concis.

En mode *audit seul*, précise en tête qu'aucun fichier n'a été modifié, numérote les problèmes détectés, et
**termine toujours le message par cette question, seule, après le rapport** (rien après elle) :

```markdown
---
**Voulez-vous que j'applique les corrections ?**
Répondez « oui » pour tout corriger, ou donnez les numéros à corriger (par exemple « 1, 3 »).
Chaque correction sera vérifiée (résultat identique) puis mesurée.
```

Si l'outil `AskUserQuestion` est disponible, pose la même question avec lui (options : « Tout corriger »,
« Choisir les corrections », « Non, garder l'audit »). Ne modifie aucun fichier avant la réponse.

## Règles

- Jamais de gain inventé ni arrondi en faveur de la correction ; un compromis (CPU ↓, mémoire ↑) se dit.
- Ne jamais dégrader la sécurité (requêtes paramétrées, validation) ni le comportement observable.
- Pas de commit, pas de reformatage, pas de dépendance nouvelle sans accord.
- Suppression assumée d'un finding : commentaire `greenskill: ignore GSxxx` avec la raison.
- Index des règles : `references/rules-index.md` (ID → titre, catégorie, langages).
