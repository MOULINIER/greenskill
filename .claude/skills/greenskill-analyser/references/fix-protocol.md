# Protocole de correction prouvée

Une correction « verte » qui change le comportement n'est pas une correction : c'est un bug.
Chaque correction suit ces 5 étapes, **une correction à la fois**.

## 1. Oracle de comportement AVANT toute modification

Choisir le premier disponible, dans cet ordre :

1. **Tests existants** qui couvrent le code touché (`Grep` le nom de la fonction dans les dossiers de tests).
   Les lancer une fois maintenant : ils doivent passer AVANT (sinon le signaler et ne pas s'en servir).
2. **Scénario de l'application** (script de charge, `run_scenario.py`, collection d'appels HTTP) qui
   imprime une sortie déterministe ou un checksum.
3. **Caractérisation** : écrire un petit pilote qui appelle le code avec des entrées représentatives et
   imprime le résultat de façon déterministe (trier ce qui n'a pas d'ordre garanti, arrondir les
   flottants), puis figer sa sortie :
   ```bash
   sh "$GS/run.sh" greenbench.py snapshot --file .greenskill/snap-<id>.json -- <commande du pilote>
   ```
   Le pilote va dans `.greenskill/` (jamais dans le code source de l'utilisateur).
4. Aucun oracle possible (code UI, effet de bord externe) → ne corriger que si l'équivalence est
   **évidente par lecture** (ex. ajout de `loading="lazy"`, `defer`, index SQL), et l'écrire dans le
   rapport (« vérifié par relecture, non testé »).

Garder une copie de l'original pour la mesure : `cp <fichier> .greenskill/before/<chemin>`
(ou s'appuyer sur `git stash`/`git worktree` si le fichier est versionné et propre).

## 2. Appliquer UNE correction minimale

- Suivre la recette de la fiche de la règle (`greenscan.py --explain GSxxx`, ou son lien dans
  `references/rules-index.md`) et les idiomes de `references/languages/<langage>.md` (ne charger que
  le langage utile).
- Diff minimal : pas de refactorisation opportuniste, pas de renommage, pas de reformatage.
- Préserver le contrat observable : valeur de retour, **ordre** des éléments, gestion des erreurs et
  exceptions, effets de bord (écritures, logs métier), arrondis, sémantique de concurrence, API publique.
- Pièges classiques : `set` perd l'ordre et les doublons ; un cache doit avoir une borne **et** une
  invalidation ; un batch SQL change le nombre de transactions ; `Promise.all` change l'ordre d'exécution
  et la charge sur le serveur distant (limiter la concurrence) ; un `JOIN` peut dupliquer des lignes.

## 3. Re-vérifier l'oracle

- Relancer les tests / le scénario / `greenbench.py verify --file .greenskill/snap-<id>.json -- <même commande>`.
- `Snapshot OK` / tests verts → garder. Sinon **annuler la correction** (restaurer depuis
  `.greenskill/before/` ou `git checkout -- <fichier>`), noter la cause, passer à la suivante.
  Ne jamais « ajuster » l'oracle pour qu'il passe.

## 4. Re-scanner contre la baseline

```bash
sh "$GS/run.sh" greenscan.py <portée> --baseline .greenskill/baseline.json --format brief
```
Attendu : le finding corrigé a disparu, **aucun nouveau** finding. Un nouveau finding introduit par la
correction = correction à revoir.

## 5. Mesurer (pour les corrections importantes)

Voir `references/measure.md`. Sans mesure, écrire « non mesuré » dans le rapport — jamais un gain inventé.

## Quand NE PAS corriger (le dire dans le rapport)

- Chemin froid, N petit et borné, gain < bruit de mesure.
- La correction dégrade nettement la lisibilité ou la sécurité (ex. concaténation SQL au lieu de
  requête paramétrée « pour aller plus vite » : interdit).
- Changement d'architecture (polling → WebSocket, ajout d'un cache distribué, pagination d'une API
  publique) : **proposer** avec plan et estimation, ne pas l'imposer sans accord de l'utilisateur.
- Note « mythe » dans la fiche de règle : le runtime optimise déjà ce motif.
