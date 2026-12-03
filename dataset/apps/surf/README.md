# SurfTrack

SurfTrack reprend le sujet national de la Nuit de l’Info 2026 consacré à Surfrider Foundation Europe, dans la continuité du sujet de 2020. Le carnet permet aux surfeurs de consigner leurs sorties et à l’association d’exploiter les relevés pour son plaidoyer sur la qualité de l’eau.

- Les surfeurs choisissent leur spot et leur nom, renseignent la date, les horaires et les effectifs observés. Le carnet affiche la ville, le spot, le waterman et la durée calculée.
- Chaque relevé distingue les baigneurs, les pratiquants nautiques, les bateaux de pêche, les bateaux de plaisance et les voiliers. Il recense les produits utilisés et les pollutions visibles.
- Le tableau des spots présente la houle, la météo, le vent, la hauteur et le sens de la marée ainsi que l’heure de la prochaine pleine mer. Les prévisions sont simulées par un fournisseur HTTP local qui actualise ses données chaque heure.
- L’observatoire affiche la fréquentation par spot, les produits et les pollutions signalés sur une période. Il télécharge les relevés détaillés au format CSV et importe les relevés de terrain, avec le numéro des lignes rejetées.

## Utiliser le carnet

Depuis la racine du dépôt, avec le SDK .NET 10 installé.

```powershell
dotnet run --project dataset/apps/surf/src -- --port 8103
```

Le carnet est accessible sur [localhost:8103](http://127.0.0.1:8103). Le port par défaut peut être remplacé par `--port` ou `ASPNETCORE_URLS`. La base SQLite est créée au premier démarrage avec 40 spots, 300 surfeurs fictifs et 8 000 sessions. La variable `Surf__Database` permet de choisir le fichier SQLite.

Les horaires de session correspondent à une même date locale. Le modèle disponible dans l’observatoire utilise l’encodage UTF-8, les virgules entre les champs et le caractère `|` entre les catégories d’un champ. Les codes des spots sont disponibles sur `/api/spots` et les identifiants des watermen sur `/api/surfers`.

## Rejouer le parcours

```powershell
py dataset/apps/surf/run_scenario.py
```

Le parcours utilise une base temporaire. Trente surfeurs enregistrent une sortie, puis le scénario importe des relevés, consulte les prévisions et le journal, ouvre l’observatoire et télécharge deux exports sur des périodes différentes. La ligne JSON contient l’empreinte des résultats et les mesures d’activité du serveur et du client. Les compteurs d’octets portent sur les corps HTTP transférés, après compression éventuelle. Le pic de mémoire engagée est relevé sous Windows pour le processus serveur depuis son démarrage.
