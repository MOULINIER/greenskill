# Évaluation de GreenSkill

Lancer les commandes depuis la racine du dépôt avec Python 3.11 ou supérieur. Sous Windows, les exemples utilisent `py`.

## Scanner sur les exemples annotés

```powershell
py eval/scanner_eval.py
```

Le rapport `eval/results/scanner_eval.md` donne la précision, le rappel et le F1, globalement et par règle et langage. Les données détaillées et les cibles indisponibles figurent dans `scanner_eval.json`. Chaque faux positif et faux négatif comptabilisé figure avec son extrait dans `scanner_errors.md`.

- Un vrai positif associe un finding et une annotation de même règle, dans le même fichier, à ±2 lignes. Chaque finding et chaque annotation servent une seule fois.
- Le rappel porte sur les couples règle-langage fournis par `greenscan --list-rules --format json`. Les autres attentes alimentent la rubrique « Couverture LLM-only ». Si la matrice est indisponible, la couverture reste indéterminée.
- Les findings supplémentaires des fichiers `bad` et les findings de la règle du cas dans `good` comptent comme faux positifs. Pour un piège, l’activation d’une règle de `trap_for` déclenche le piège et chaque finding correspondant compte comme faux positif. Le taux rapporte les pièges déclenchés aux pièges analysés.
- Les autres findings des pièges et des fichiers `good` sont dénombrés à part. La vérité terrain des applications décrit les défauts semés. Les findings hors de ces annotations ont leur propre compteur.
- Pour chaque application, le rapport donne la proportion de défauts semés détectés, parmi les défauts statiques puis parmi tous les défauts, et le rappel sur les couples implémentés. Les débits utilisent les compteurs du scanner et le temps mesuré par le harnais, démarrage du processus compris.

## Corpus public tenu à l’écart

Constituer le corpus selon [le protocole de collecte](heldout/README.md), puis lancer l’analyse et la revue.

```powershell
py eval/heldout_eval.py
py eval/heldout/label_assist.py
py eval/heldout/label_assist.py --summary
```

`heldout_eval.md` et `heldout_eval.json` donnent les décomptes par dépôt, règle, catégorie et sévérité. Le harnais applique les exclusions du manifeste et du compteur de lignes du corpus. La densité utilise les lignes effectivement comptées par greenscan. La graine fixe et les tours successifs entre dépôts favorisent la diversité des dépôts et des règles. Le tirage vise 60 findings, au plus cinq par règle. Une couverture faible peut produire un échantillon plus petit. Renseigner `verdict` avec `tp`, `fp` ou `debatable` et motiver les cas ambigus dans `comment`. Le résumé calcule la précision parmi les verdicts tranchés avec un intervalle de Wilson à 95 %. Le tirage privilégie la diversité et la précision rapportée décrit l’échantillon revu. Conserver le corpus et ses verdicts à l’écart du réglage du scanner.

## Comparaison des corrections par Claude Code

```powershell
py eval/llm_ab/run_ab.py --dry-run
py eval/llm_ab/run_ab.py --apps musee explorateur surf --conditions none green-claude greenskill --reps 3 --model sonnet --max-turns 60 --parallel 3
```

Les trois conditions reçoivent le même prompt, les mêmes sources applicatives et les mêmes limites. Le protocole du jeu de données écarte les commentaires-indices. La vérité terrain, la solution et le scénario restent dans le dépôt d’évaluation. Chaque essai se déroule dans une copie temporaire avec une configuration Claude Code isolée et le skill de sa condition, le cas échéant.

Après chaque essai, le harnais compare le checksum et les mesures de l’application à l’original et à la solution de référence. Un défaut compte comme corrigé si la modification touche sa région initiale à ±3 lignes, si sa métrique baisse et si le checksum concorde. Le score repose sur le diff Git et le scénario instrumenté. Greenscan n’intervient pas dans ce score.

Le [protocole A/B](llm_ab/README.md) détaille les prérequis, l’isolation vérifiée et l’interprétation du rapport.
