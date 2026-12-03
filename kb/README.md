# Base de connaissances GreenSkill

Les fiches de `rules/` suivent la section 3 du [contrat](../docs/contracts.md).
La section 1 fixe l’identifiant et le périmètre des règles. Les titres, explications
et recettes sont rédigés en français, avec un titre anglais dans `title_en`.

## Ajouter une règle

1. Ajouter ou vérifier l’ID dans le tableau du contrat, puis créer `rules/GSxxx.toml`.
2. Choisir la catégorie d’après le préfixe et préciser sévérité, mode de détection
   et langages concernés. Donner le mécanisme de surconsommation, son ordre de
   grandeur, une correction réalisable et les conditions où elle aide.
3. Écrire au moins une paire `bad`/`good` par langage déclaré, avec douze
   lignes maximum par extrait. Utiliser `framework` pour nommer un ORM, une
   bibliothèque ou une hypothèse nécessaire à la validité de la paire.
4. Vérifier les références dans l’état de l’art et vérifier les résultats avant de
   présenter un chiffre empirique comme mesuré.
5. Valider et régénérer depuis la racine du dépôt.

```powershell
py tools/build_kb.py --check
py tools/build_kb.py
```

## Schéma des règles

| Champ | Valeur |
|---|---|
| `id`, `title`, `title_en` | ID identique au nom du fichier, titres français et anglais. |
| `category` | `cpu`, `memory`, `io`, `network`, `db`, `frontend`, `idle`, `infra` ou `ai`. |
| `severity` | `blocker`, `critical`, `major`, `minor` ou `info`. |
| `detection` | `static` pour le motif déterministe, `heuristic` pour le signal contextuel, `llm` pour la revue. |
| `languages` | Codes du contrat, un exemple au moins pour chacun. Les guides regroupent HTML et CSS dans `html-css.md`. |
| `complexity` | Variation de complexité, du nombre d’opérations ou du volume transféré. |
| `impact` | Table `cpu`, `memory`, `io`, `network`. Chaque entier de 0 à 3 indique un impact potentiel. |
| `why`, `fix`, `when_not_to_fix` | Mécanisme, recette et exceptions. |
| `measured` | Chaîne vide par défaut. Le générateur découvre les dossiers `dataset/cases/*/GSxxx-*`. Un chemin de référence explicite est également accepté. |
| `refs` | Table de listes `creedengo`, `rgesn`, `bp115`, `linters` et `other`. |
| `[[examples]]` | `language`, `bad`, `good` et éventuellement `framework`. |

Le générateur lit le dernier résultat du harnais si disponible et affiche les
ratios des temps médians du noyau à checksum égal, y compris les régressions.
Les liens vers le corpus apparaissent dès la présence du dossier du cas.

## Provenance

Renseigner uniquement les identifiants vérifiés dans
[l’état de l’art](../docs/research/state-of-the-art.md). Utiliser les numéros du
millésime 2024 pour le RGESN, les codes `RWEB_NNNN` pour les 115 bonnes pratiques
et préciser l’analyseur pour les linters. Une référence incertaine peut rester vide
ou être documentée par une URL dans `refs.other`. Les correspondances décrivent
le périmètre commun d’une règle et d’un référentiel. Les détections disponibles
figurent dans la sortie de `greenscan --list-rules`.

La projection JSON du scanner suit strictement la section 3bis. Les références
aux linters et les URL sont publiées dans les fiches et le catalogue Markdown.
La génération conserve les règles présentes uniquement dans le stub du scanner.

## Dépendances

[`libs/heavy-deps.toml`](libs/heavy-deps.toml) donne des ordres de grandeur en kB
pour la dépendance et son alternative. `size_bases` documente la mesure par
écosystème. Un bundle JS minifié et gzip se mesure différemment d’une archive
de distribution serveur. Une valeur zéro correspond à l’absence de dépendance
à distribuer pour le cas illustré. Tester le poids avec les versions et les
options du projet avant de comparer.
