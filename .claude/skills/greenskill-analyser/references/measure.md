# Mesurer au lieu d'affirmer - `greenbench.py`

`$GS` = dossier `scripts/` du skill. Toutes les commandes passent par `sh "$GS/run.sh" greenbench.py …`
(ou `py -3 "$GS/greenbench.py" …` sous PowerShell sans `sh`).

## Quel mode ?

| Situation | Mode | Commande |
|---|---|---|
| Fonction Python pure (synchrone) | `py` (in-process, alloc. via tracemalloc) | `greenbench.py py --before before_mod:fn --after pkg.mod:fn --args-json '[10000]'` |
| Tout autre langage, script, CLI, scénario d'appli | `cmd` (processus enfants alternés, CPU + pic mémoire : pic commit sous Windows, pic RSS sous Linux/macOS) | `greenbench.py cmd --before "<cmd avant>" --after "<cmd après>" --runs 7` |
| Oracle de non-régression | `snapshot` puis `verify` (SHA-256 du stdout exact) | voir `fix-protocol.md` |

Les deux modes comparent aussi les sorties (stdout ou valeur de retour) : `Results/Stdout OK` est
obligatoire pour publier un gain ; `DIFFERENT` = la correction change le comportement → annuler.

## Préparer l'« avant » et l'« après »

Les deux versions doivent coexister le temps de la mesure, **hors du code source** :

- Copie : `.greenskill/before/<fichier>` (faite avant la correction, cf. `fix-protocol.md`).
- Python `py` : lancer depuis `.greenskill/bench/` où l'on copie `before_<module>.py`, et mettre le
  projet dans `PYTHONPATH` pour importer la version corrigée.
- `cmd` : un petit pilote par version (`.greenskill/bench/drive_before.*`, `drive_after.*`) qui exécute
  le code concerné **en boucle sur une taille N réaliste** et imprime un résultat déterministe.
  Sinon le démarrage du processus (≈ 50-300 ms) noie le gain : le ratio CPU tombe vers 1× et peut
  même s'inverser. Viser ≥ 100 ms de travail utile par exécution.
- Réseau / BDD : compter plutôt que chronométrer (nombre de requêtes SQL, d'appels HTTP, octets
  transférés) avec l'instrumentation existante de l'appli ou un compteur dans le pilote ; c'est la
  métrique qui baisse vraiment (N+1 → 1) et elle est indépendante de la machine.

## Lire et rapporter

Sortie Markdown (`--json` pour la machine) : médianes avant/après et ratio `B/A` (> 1 = mieux).
- Rapporter le **ratio** (ex. « CPU ÷ 4,2 à N = 10 000 ») et la taille N : un gain dépend de N.
- Énergie (J) et gCO₂e sont **des estimations ±50 %** (modèle CPU-TDP × temps CPU + mémoire,
  intensité carbone FR/EU/monde) : toujours les donner avec la mention « estimation ».
- Un ratio entre 0,9× et 1,1× = **pas de gain mesurable** : le dire (« mythe » possible), ne pas
  arrondir en faveur de la correction. Un compromis (CPU ↓ mais mémoire ↑) se rapporte tel quel.
- Extrapoler au service réel seulement avec une hypothèse explicite (« à 10 000 requêtes/jour… »).

## Budget

Mesurer les 1 à 3 corrections les plus importantes, pas toutes : la mesure elle-même consomme.
`--runs 5` suffit si l'écart est net ; augmenter seulement si l'IQR chevauche.
