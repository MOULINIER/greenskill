# Comparaison des corrections par Claude Code

## Lancement

Le harnais utilise Python 3.11+, Git, Claude Code authentifié et les runtimes des applications choisies. La condition `green-claude` utilise Bash et `jq` pour l’audit. Le harnais détecte `jq` dans le `PATH` ou sous `eval/llm_ab/baselines/bin/`. Sous Windows, Git Bash est détecté à côté de Git si `CLAUDE_CODE_GIT_BASH_PATH` est absent. [Installation de jq](https://jqlang.org/download/).

```powershell
py eval/llm_ab/run_ab.py --dry-run --apps musee explorateur surf
py eval/llm_ab/run_ab.py --apps musee explorateur surf --conditions none green-claude greenskill --reps 3 --model sonnet --max-turns 60 --parallel 3
```

`--dry-run` affiche le répertoire de travail et les arguments des processus, avec des marqueurs pour les dossiers temporaires. Par défaut, le harnais lance un essai par couple application-condition, avec trois sessions Claude en parallèle et 1 200 secondes par session. Les scénarios sont mesurés en série et disposent chacun de 120 secondes. `--timeout` et `--scenario-timeout` modifient ces délais en secondes.

Le harnais clone Green Claude de l’Institut du Numérique Responsable dans `baselines/` et vérifie la révision `63446b6be771476d0dd73ba5db5c2c37c8379277`. Il reproduit la partie « skill » de `install.sh` en copiant le dossier `skills/green-claude` dans `.claude/skills/green-claude/` du bac, avec les scripts exécutables. Les hooks optionnels et l’installation via le gestionnaire de plugins constituent des configurations supplémentaires et restent désactivés pour cette comparaison. [README à la révision épinglée](https://github.com/Institut-du-Numerique-Responsable/green-claude/blob/63446b6be771476d0dd73ba5db5c2c37c8379277/README.md).

## Isolation vérifiée sur Claude Code 2.1.335

Chaque bac est créé dans le dossier temporaire du système, hors de l’arborescence du dépôt. Au lancement de Claude Code, il contient `src/`, le commit Git initial et le skill attribué par la condition, le cas échéant. Les copies omettent les répertoires de compilation et les caches régénérables. Le dossier temporaire de configuration est distinct du bac.

- Un essai diagnostique avec `--output-format stream-json --verbose` a comparé deux skills témoins, l’un utilisateur et l’autre projet. Le message `system/init` a listé les deux dans la configuration par défaut et uniquement le témoin projet avec `--setting-sources project`. Les skills intégrés à Claude Code étaient présents dans les deux essais.
- `CLAUDE_CONFIG_DIR` pointe vers un dossier temporaire. Sur cette machine, le dossier vide ne trouvait pas le compte connecté. La copie de `.credentials.json` seule a permis l’authentification avec l’abonnement existant. Le fichier temporaire disparaît avec le dossier de l’expérience. Le harnais accepte aussi les variables d’authentification Anthropic configurées dans l’environnement.
- Le message d’initialisation a confirmé une liste MCP vide avec `--strict-mcp-config` et le mode `bypassPermissions`. Ce mode permet les modifications et Bash sans interaction. `--no-session-persistence` évite la réutilisation des sessions et le réglage `autoMemoryEnabled=false` désactive la mémoire automatique.
- Le harnais utilise `--print --output-format json` et conserve le résultat CLI, les tokens par type, les tours, le coût estimé et les durées. Le même alias de modèle et le même prompt s’appliquent aux trois conditions.

Cette isolation contrôle le contexte Claude Code et le contenu initial des bacs. Bash s’exécute avec les permissions du compte local. Exécuter les essais dans un environnement de développement dédié si une isolation du système de fichiers est nécessaire.

## Mesures et résultats

L’oracle externe exécute une fois l’original et la solution, puis la source modifiée après chaque essai exploitable. Un checksum modifié ou un scénario candidat en échec compte comme régression fonctionnelle quand la référence originale est disponible. La couverture des défauts combine le diff Git sur les lignes d’origine et la variation de la métrique instrumentée. Les verdicts `touched` et `untouched` conservent les modifications locales et les absences de changement. Pour une région commune ou une même métrique, le verdict reste un indicateur d’attribution. Les compteurs déterministes se comparent directement. Le CPU et le temps écoulé peuvent varier avec la charge de la machine.

La part du gain de la solution est `(original − candidat) / (original − solution)`. Un résultat négatif indique une dégradation et une valeur supérieure à 100 % un gain supérieur à la référence. Une référence sans gain mesuré, une mesure manquante ou un checksum invalide laisse la part du gain indéfinie. Le rapport indique les essais évalués et les échecs. Les moyennes de coût et de tokens utilisent les essais ayant publié ces valeurs. Le total de tokens additionne l’entrée nouvelle, les lectures et créations de cache et la sortie.

Chaque expérience produit `results/<horodatage>/runs.jsonl`, `summary.json` et `summary.md`. `details/` contient la sortie brute et le diff de chaque essai. `runs/<horodatage>/` conserve les bacs après leur exécution.
