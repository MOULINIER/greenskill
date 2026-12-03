# GreenSkill - conception du skill `greenskill-analyser`

Ce document explique **pourquoi** le skill est construit ainsi, quels mécanismes de Claude Code il
utilise (vérifiés, avec sources) et comment l'installer : skill de projet, plugin, claude.ai, CI.

## 1. Objectif

Défi « GreenSkill » (Nuit de l'Info 2026, sponsor Salvia Développement) : un skill Claude qui, pendant le
développement ou la maintenance, **détecte et corrige** les structures de code surconsommatrices (CPU,
mémoire, E/S, réseau…), activé par « réduis la consommation de [telle portion de code] » ou par la
commande `/greenskill-analyser`, et applicable au code du sujet national (applis web : musée, cockpit
d'explorateur avec télémétrie, suivi de sessions de surf).

## 2. Choix de conception

| Choix | Raison |
|---|---|
| **Un seul skill**, mesure intégrée | Un utilisateur dit « réduis la consommation » : il attend détection + correction + preuve en un geste. Deux skills = deux descriptions en concurrence dans le contexte et un risque de ne déclencher que la moitié du travail. |
| **Déterministe d'abord** (`greenscan`, stdlib, ms) | Le LLM ne relit pas tout le dépôt : il lit les ~40 zones signalées. Moins de tokens = moins d'énergie côté IA : la sobriété s'applique aussi à l'outil. Le résultat est reproductible (même entrée → mêmes findings, score A-G). |
| **Revue IA ciblée** (`references/llm-checklist.md`) | Ce que l'analyse statique ne voit pas (N+1 réparti sur plusieurs fonctions, cache/TTL absent, polling vs push, télémétrie non groupée, pagination, compression, rétention, appels IA, chargement ORM). La checklist donne des **motifs Grep** : on cherche, on ne lit pas tout. |
| **Correction prouvée** (`references/fix-protocol.md`) | Oracle de comportement **avant** de modifier (tests > scénario > `greenbench snapshot`), une correction à la fois, retour arrière si la sortie change, re-scan `--baseline` (le finding disparaît, rien de nouveau). |
| **Mesurer, ne pas affirmer** (`references/measure.md`) | `greenbench` compare avant/après (sorties identiques exigées), ratio à N donné, énergie et CO₂ **estimés ±50 %**. Pas de chiffre → « non mesuré ». Un « mythe » (motif optimisé par le runtime) est dit honnêtement. |
| **Divulgation progressive** | SKILL.md ≈ 112 lignes (flux impératif). Les références méthodo (4 fichiers courts) et les fiches générées par WS-B (`references/languages/<lang>.md`, `references/rules/…`, `rules-index.md`) ne sont chargées qu'au besoin ; `greenscan --explain GSxxx` donne la fiche d'une seule règle (encore moins de tokens). |
| **Trois modes** | *audit seul* (défaut sans argument, aucune modification, rapport priorisé), *corriger* (sur demande explicite), *revue de diff/PR* (`--changed`, seulement les nouveaux problèmes). |
| **Changements d'architecture proposés, pas imposés** | Polling → SSE, cache distribué, pagination d'API publique : on propose un plan chiffré, l'utilisateur décide. |
| **Garde vert** (hook PostToolUse) | Pendant que Claude code, chaque Edit/Write est re-scanné ; un nouveau problème majeur de haute confiance est renvoyé immédiatement à Claude (`additionalContext`). Silencieux sinon, ne bloque jamais. |
| **Dossier de travail `.greenskill/`** | Baseline JSON, snapshots, copies « avant », pilotes de mesure : jamais dans le code source, auto-ignoré par git (`.greenskill/.gitignore` = `*`). |

Différence avec l'existant (ex. `green-claude` de l'Institut du Numérique Responsable, catalogue de
bonnes pratiques en Markdown) : un catalogue dit **quoi** regarder ; GreenSkill **trouve** (scanner
multi-langages), **corrige sans régression** (oracle) et **prouve** (mesure), en lisant le minimum.

## 3. Arborescence livrée (WS-F)

```
.claude/skills/greenskill-analyser/
  SKILL.md                         flux de travail (frontmatter + 7 étapes)
  references/llm-checklist.md      revue IA : ce que le scanner ne voit pas (motifs Grep)
  references/fix-protocol.md       oracle → correction minimale → vérification → re-scan
  references/measure.md            greenbench py/cmd/snapshot/verify, lecture honnête des chiffres
  references/report-template.md    modèle de rapport (corriger / audit / revue de PR)
  references/rules/…, languages/…  (générés par tools/build_kb.py, WS-B)
  scripts/run.sh                   lanceur Python multiplateforme (WS-F)
  scripts/greenscan.py, greenscan/ (WS-A) · scripts/greenbench.py (WS-D)
.claude-plugin/plugin.json         plugin « greenskill » (le dépôt est le plugin)
.claude-plugin/marketplace.json    marketplace « greenskill » (source "./")
hooks/hooks.json                   hook garde vert du plugin
.github/workflows/greenskill.yml   CI : SARIF → code scanning + commentaire de delta de score
tools/package_skill.py             dist/greenskill-analyser.zip (claude.ai) et dist/greenskill-plugin/
```

## 4. Mécanismes Claude Code vérifiés (Claude Code 2.1.335, décembre 2026)

Sources : <https://code.claude.com/docs/en/skills.md>, `…/hooks.md`, `…/plugins-reference.md`,
`…/plugin-marketplaces.md`, `…/slash-commands.md`, `…/permissions.md`,
<https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview>,
<https://support.claude.com/en/articles/12512198-creating-custom-skills>. « (testé) » = vérifié par un
essai réel `claude -p` sur cette machine (Windows 11, Git Bash).

**Frontmatter SKILL.md**
- Champs Claude Code : `name`, `description`, `when_to_use`, `argument-hint`, `arguments`,
  `disable-model-invocation`, `user-invocable`, `allowed-tools`, `disallowed-tools`, `model`, `effort`,
  `context` (`fork`), `agent`, `background`, `hooks`, `paths`, `shell`, `metadata`. Champs inconnus ignorés.
- `name` : ≤ 64 caractères, minuscules/chiffres/tirets, sans « anthropic » ni « claude » (doc API) ;
  `description` : ≤ 1 024 caractères, sans balises XML (doc API). Dans Claude Code, `description` +
  `when_to_use` sont tronqués à 1 536 caractères dans la liste des skills (budget global ≈ 1 % du contexte).
  → description de 611 caractères, bilingue, avec les formulations déclencheuses.
- Le dossier (ou `name`) devient la commande : `.claude/skills/greenskill-analyser/` → `/greenskill-analyser` ;
  dans un plugin : `/greenskill:greenskill-analyser`.
- `allowed-tools` : liste séparée par espaces/virgules ou YAML ; motifs `Bash(cmd *)` (`*` = n'importe quel
  texte). Autorisation valable pendant le tour qui invoque le skill. Nous pré-autorisons uniquement la lecture
  (`Read Grep Glob`) et `greenscan` (analyse en lecture seule) ; **pas** `greenbench`, qui exécute des
  commandes arbitraires, ni Edit/Write : modifier le code de l'utilisateur reste soumis à ses permissions.
- Substitutions dans le corps : `$ARGUMENTS`, `$ARGUMENTS[N]`/`$N`, `${CLAUDE_SKILL_DIR}`,
  `${CLAUDE_SESSION_ID}`, `${CLAUDE_PROJECT_DIR}`… `${CLAUDE_SKILL_DIR}` est remplacé par un chemin absolu
  à barres obliques `C:/Users/…/greenskill-analyser` sous Windows (testé).
- Injection dynamique `` !`cmd` `` : existe. **Non utilisée** volontairement : les arguments sont souvent en
  langage naturel (« la fonction export_csv »), la commande s'exécuterait sans que Claude puisse choisir la
  portée, et ce n'est pas portable sur claude.ai.
- `hooks` dans le frontmatter : autorisés, même format que settings ; actifs **après** l'invocation du skill
  et jusqu'à la fin de la session (testé : hook PostToolUse déclenché après un Write en mode `-p`).
  Selon le mode d'installation et la version de Claude Code, les variables exposées diffèrent :
  `${CLAUDE_SKILL_DIR}` (dossier du skill, parfois non substitué dans les hooks de frontmatter),
  `${CLAUDE_PROJECT_DIR}` (racine du projet en mode skill de projet) ou `${CLAUDE_PLUGIN_ROOT}` (racine du
  plugin en mode plugin, ou dossier du skill dans certaines versions). La commande du hook de frontmatter
  applique donc deux règles :
  1. **garde anti-doublon plugin** : si `${CLAUDE_PLUGIN_ROOT}` est défini et contient `hooks/hooks.json`, le
     hook du frontmatter rend la main immédiatement (`exit 0`) car `hooks/hooks.json` du plugin tourne déjà ;
  2. **résolution portable de `run.sh`** : teste dans l'ordre `${CLAUDE_SKILL_DIR}/scripts/run.sh`,
     `${CLAUDE_PLUGIN_ROOT}/scripts/run.sh`, `${CLAUDE_PROJECT_DIR}/.claude/skills/greenskill-analyser/scripts/run.sh`,
     puis le chemin relatif `.claude/skills/greenskill-analyser/scripts/run.sh`.
  En filet de sécurité supplémentaire, `greenscan --hook` mémorise par session les empreintes déjà signalées :
  un éventuel second passage reste silencieux.

**Hooks PostToolUse**
- Entrée JSON (stdin) : `session_id`, `transcript_path`, `cwd`, `permission_mode`, `hook_event_name`,
  `tool_name`, `tool_input` (`file_path`, `content`…), `tool_response` (pour Write/Edit : `filePath`,
  `originalFile`, `structuredPatch`…), `tool_use_id`, `duration_ms` (testé).
- Matcher `Edit|Write|MultiEdit` = liste exacte de noms d'outils.
- Sortie : `{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"…"}}` sur stdout,
  code 0 ; ce texte est injecté dans le contexte de Claude (testé). Code 2 = stderr montré à Claude (l'outil
  a déjà tourné) : nous ne l'utilisons pas (jamais bloquant). `timeout` en secondes (défaut 600 ; nous : 10).
- Shell : `bash` par défaut (Git Bash sous Windows), `powershell` si Git Bash absent. Un hook Edit/Write ne
  voit pas les fichiers réécrits par une commande Bash.
- Variables : `${CLAUDE_PLUGIN_ROOT}` (hooks de plugin), `$CLAUDE_PROJECT_DIR` (hooks de settings).

**Plugins**
- `.claude-plugin/plugin.json` : seul `name` (kebab-case) est obligatoire ; `version`, `description`,
  `author{name}`, `keywords`… Dossiers par défaut à la racine du plugin : `skills/`, `hooks/hooks.json`,
  `commands/`, `agents/`. Le champ `skills` **ajoute** des dossiers (chemins `./…` internes au plugin) : nous
  déclarons `"./.claude/skills/"` pour réutiliser le skill du dépôt sans copie. `hooks/hooks.json` est chargé
  automatiquement (ne pas le redéclarer dans le manifeste).
- `.claude-plugin/marketplace.json` : `name`, `owner{name}`, `plugins[]` (`name`, `source`). `source: "./"` =
  le dépôt est à la fois marketplace et plugin. `claude plugin validate .` → « Validation passed » (testé).
- Contrepartie : installer le plugin depuis ce dépôt copie tout le dépôt (datasets compris) dans le cache.
  Pour une diffusion sobre, `py -3 tools/package_skill.py --plugin` produit `dist/greenskill-plugin/`
  (manifeste + skill + hook, ≈ 650 Ko non compressés) à publier comme dépôt/marketplace dédié.

**claude.ai / API**
- Zip dont la racine est **le dossier du skill** (`greenskill-analyser/SKILL.md`), un seul SKILL.md.
- Le validateur d'upload (cf. `quick_validate.py` du skill-creator officiel) n'accepte que `name`,
  `description`, `license`, `allowed-tools`, `metadata`, `compatibility` et refuse `<`/`>` dans la description :
  `tools/package_skill.py` retire `hooks` et `argument-hint` de la copie zippée (pas du skill source).
- Le centre d'aide claude.ai indique une description ≤ 200 caractères alors que la doc API indique 1 024 :
  si l'upload refuse la description, la raccourcir dans la copie zippée (point ouvert).
- Sur claude.ai, `${CLAUDE_SKILL_DIR}` n'est pas substitué : SKILL.md précise « le dossier où tu as lu ce
  fichier » ; les scripts tournent dans le bac à sable Linux (`sh run.sh` → `python3`).

## 5. Python multiplateforme : `scripts/run.sh`

Sous Windows, `python3` et `python` sont souvent des **alias du Microsoft Store** qui n'exécutent rien
(code retour 49, vérifié sur la machine de dev) ; seul `py -3` fonctionne. `run.sh` :
1. utilise `$GREENSKILL_PYTHON` s'il est défini ;
2. sinon essaie `py -3`, `python`, `python3` (Windows) ou `python3`, `python` (POSIX), en vérifiant
   réellement `sys.version_info >= (3, 10)` ;
3. met en cache le chemin de l'exécutable trouvé (`$TMPDIR/greenskill-python-path`) : le démarrage passe de
   ≈ 480 ms à ≈ 270 ms sous Windows (un lancement de Python évité), ce qui compte pour le hook.

`sh` est disponible partout où Claude Code tourne avec Git Bash (Windows), et sur Linux/macOS. Sous
PowerShell seul : `py -3 <skill>/scripts/greenscan.py …`.

## 6. Installation

**Skill de projet** (le plus simple) : copier `.claude/skills/greenskill-analyser/` dans le dépôt cible.
`/greenskill-analyser [portée]`, ou simplement « réduis la consommation de src/export.py ».

**Plugin** (skill + garde vert toujours actif) :
```
/plugin marketplace add <owner>/<repo>
/plugin install greenskill@greenskill
```

**Garde vert sans plugin** (opt-in, `.claude/settings.json` du projet) :
```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write|MultiEdit",
        "hooks": [
          {
            "type": "command",
            "command": "sh \"$CLAUDE_PROJECT_DIR/.claude/skills/greenskill-analyser/scripts/run.sh\" greenscan.py --hook || true",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```
(Non activé dans ce dépôt : les datasets contiennent volontairement du code « mauvais ».)
Sans activation explicite, le hook du frontmatter du skill s'active de toute façon dès la première
invocation du skill dans la session.

**claude.ai** : `py -3 tools/package_skill.py` → `dist/greenskill-analyser.zip` → Paramètres →
Fonctionnalités → Skills → importer.

**CI GitHub** : `.github/workflows/greenskill.yml` scanne la base et la PR avec le même scanner, envoie le
SARIF des fichiers modifiés à GitHub code scanning (annotations dans la PR) et poste/actualise un
commentaire « score base → PR, nouveaux findings ». Non bloquant par défaut (`GREENSKILL_FAIL_ON: major`
pour bloquer). Exclusions configurables (`GREENSKILL_EXCLUDE`).

## 7. Essais réels (`claude -p`, 3 décembre 2026)

Protocole : copie temporaire de `dataset/apps/<appli>/src` (sans `GROUND_TRUTH.toml`) + le skill dans
`.claude/skills/`, dépôt git neuf, `claude -p "<prompt>" --output-format stream-json --verbose`,
analyse des appels d'outils. 6 essais (Haiku pour le déclenchement, Sonnet pour le flux complet).

| # | Modèle | Appli | Prompt | Skill déclenché | Observations |
|---|---|---|---|---|---|
| 1 | Haiku | explorateur (Py) | « réduis la consommation de src/store.py » | oui | En `-p` sans règle, l'outil Skill lui-même demande une autorisation (`Skill(greenskill-analyser)`) : refusé, Claude a fait l'analyse à la main. |
| 2 | Haiku | explorateur (Py) | « réduis la consommation de src/mission.py » | oui | `greenscan` exécuté **sans demande d'autorisation** (pré-autorisation `allowed-tools` effective) ; 4 corrections dont une attente active trouvée par la revue IA (invisible au scanner) ; score D → A ; gain honnêtement « non mesuré » (Python du pilote refusé). |
| 3 | Sonnet | musée (JS) | « Réduis la consommation de src/museum.js » | oui | Flux complet : scan → checklist (N+1 SQL que le scanner ne voyait pas) → snapshot `greenbench` → 4 corrections vérifiées une à une → `--baseline` → mesures : requêtes SQL 613 → 3 et CPU ÷ 9,5 ; appels HTTP 4 → 1 ; un gain marginal (÷ 1,1) rapporté comme tel ; pagination **proposée** (réponse 1,67 Mo → 33 Ko) sans être imposée. Score C → A. 0,69 $. |
| 4 | Haiku | surf (C#) | « Can you audit this codebase and tell me how to make it greener? Don't modify anything. » | non | Haiku a lu SKILL.md à la main ; ses `greenscan` hors invocation du skill ne bénéficient pas de `allowed-tools` → refusés. |
| 5 | Haiku | surf (C#) | idem, après renforcement des déclencheurs anglais | non | Haiku évite le scanner car « il écrit une baseline » alors que l'utilisateur a dit « ne rien modifier » → correctif : le mode audit n'écrit plus rien. |
| 6 | Sonnet | surf (C#) | idem | oui | Mode audit respecté (aucun fichier écrit), scanner + checklist, bug de pagination trouvé par la revue IA (8 000 lignes lues pour 24 affichées), rapport priorisé avec effort S/M/L, « aucun gain mesuré » explicite. |

Corrections apportées au skill suite aux essais : une opération par appel Bash (les `cd … && mkdir …`
déclenchaient des demandes d'autorisation), lecture d'un fichier entier seulement sous ~150 lignes, mode
audit sans écriture disque, déclencheurs anglais plus génériques.

Limites constatées : Haiku sous-déclenche sur des prompts anglais génériques (Sonnet déclenche) ; les
modèles lisent encore souvent les petits fichiers en entier (acceptable sous 150 lignes) ; en mode
non interactif il faut autoriser `Skill(greenskill-analyser)` (`--allowedTools`) - en interactif,
l'utilisateur valide simplement l'invocation.

Hook garde vert vérifié à part : JSON PostToolUse simulé sur un fichier contenant une concaténation en
boucle → `additionalContext` « 1 nouveau problème … GS101 » en ≈ 0,5 s sous Windows ; second passage
silencieux (empreintes mémorisées par session) ; code retour 0 dans les deux cas.
