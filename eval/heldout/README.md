# Corpus d’évaluation indépendant de GreenSkill

Ce corpus réunit **12 projets publics**, issus de **9 éditions de la Nuit de l’Info (2018–2026)**, pour **41 939 lignes de code**. Il est destiné à mesurer la précision de GreenSkill après annotation manuelle. Figer les règles du scanner avant de lancer l’évaluation évite de les adapter aux résultats de ce corpus.

## Sélection

La recherche a été effectuée sur GitHub le 3 décembre 2026 avec `gh search repos`. Elle combinait les variantes `nuit de l'info`, `nuitdelinfo`, `nuit-de-l-info`, des requêtes par année telles que `ndi 2023`, `ndi2024` et `nuit info 2022`, le thème `topic:nuitdelinfo` et des filtres Java, Python et C#. Des recherches ciblées sur l’explorateur de 2018 et le sujet Surfrider de 2020 ont complété le repérage. [Archives officielles](https://www.nuitdelinfo.com/archives) · [Sujet 2018](https://www.nuitdelinfo.com/sujets/sujet-N2I-2018.pdf) · [Édition 2020](https://www.nuitdelinfo.com/archives/2020)

Les descriptions, README, arborescences et fichiers source ont servi à confirmer l’origine des projets, la présence de fonctionnalités propres à l’équipe et les technologies utilisées. Les dépôts vides, les simples squelettes et les forks ont été écartés. La sélection visait entre 1 000 et 30 000 lignes propres par dépôt, des équipes distinctes et un éventail de piles web et mobiles. Les deux projets publics de 2026 reflètent leur état le jour de la sélection. Cet échantillon de convenance ne mesure pas la représentativité de l’ensemble des équipes.

Le manifeste donne le SHA complet, l’année de participation, le sujet, les langages principaux et les LOC par langage. La confiance `high` indique que l’année figure dans le nom, la description ou la documentation du dépôt et concorde avec son historique. Les licences correspondent aux licences de dépôt identifiées sur GitHub. `NOASSERTION` indique qu’aucune licence de dépôt n’a été identifiée.

## Reproduire le corpus

Depuis la racine de GreenSkill, avec Git et Python 3.11 ou ultérieur :

```powershell
py eval/heldout/fetch.py
```

Le script crée les clones superficiels dans `eval/heldout/repos/`, dossier ignoré par Git. Si la branche par défaut a avancé, il demande le SHA du manifeste à GitHub avant de l’extraire. Un dossier déjà présent est conservé et sa révision et son origine sont vérifiées. Sous macOS ou Linux, utiliser `python3` à la place de `py`.

## Comptage des lignes

`loc.py` compte les lignes physiques, y compris les commentaires, les lignes vides et les tests, dans les fichiers source suivis par Git. L’extension détermine le langage. Par exemple, un composant `.vue` est compté comme Vue dans son intégralité. Les dépendances, répertoires de compilation, fichiers minifiés, fichiers de verrouillage, binaires et médias sont exclus. Les motifs `exclude` du manifeste complètent ce filtre pour les copies de bibliothèques, sorties de compilation, migrations générées et exports de bases identifiés pendant la sélection. Appliquer le même périmètre lors de l’évaluation.

```powershell
py eval/heldout/loc.py eval/heldout/repos/rigwild__nuit-info-2020 --exclude "srv/*"
```

Appliquer chaque motif `exclude` avec une option `--exclude` séparée. Dans `Augustin-Erceville/Nuit2Info2025`, les chemins `src/Bdd/config.php` et `src/bdd/config.php` entrent en collision sur un système de fichiers Windows insensible à la casse. Les deux fichiers sont exclus du périmètre sur toutes les plateformes pour obtenir les mêmes LOC.

| Langage | LOC |
|---|---:|
| TypeScript | 15 790 |
| PHP | 13 792 |
| CSS | 2 313 |
| JavaScript | 2 312 |
| Vue | 1 578 |
| SCSS | 1 436 |
| Java | 977 |
| HTML | 904 |
| C# | 830 |
| Dart | 699 |
| Twig | 625 |
| Python | 624 |
| SQL | 59 |
| **Total** | **41 939** |
