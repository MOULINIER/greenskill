# Musée des réussites de l’Humanité · 2006–2046

Le musée propose une interprétation du sujet national 2026 de la Nuit de l’Info. La visite est libre, gratuite et sans compte. Douze salles relient des réussites dans des domaines comme l’énergie, le vivant, l’habitat ou les cultures ouvertes. Le catalogue rassemble 600 pièces, accompagnées de 3 000 avis de démonstration. Les fiches distinguent les repères historiques documentés des scénarios de démonstration.

- Explorer les salles, le catalogue paginé et les collections transversales.
- Parcourir le programme des expositions temporaires et retrouver les favoris du public.
- Rechercher une pièce par titre ou mot-clé.
- Lancer une des quatre visites guidées et consulter le commentaire du guide sur chaque fiche.

## Démarrage

Depuis `dataset/apps/musee`, avec Node.js 26 et Python 3.14 pour le scénario de visite.

```powershell
node src/server.js
```

Le musée est accessible à l’adresse `http://127.0.0.1:8101`. L’option `--port 8121` change le port. Le service du guide démarre dans le même processus sur un port local attribué automatiquement.

```powershell
py run_scenario.py
py run_scenario.py --src solution/src
```

Le scénario simule cinquante visites, rejoue les préfixes des recherches et arrête le serveur. Il produit une ligne JSON. Le checksum couvre le texte HTML et les données de visite, notamment les douze cartes affichées sur chacune des cinquante pages du catalogue et les résultats des termes de recherche complets. Les compteurs HTTP mesurent les corps des réponses dans leur encodage de transport, en excluant les en-têtes et les routes de mesure. Le pic d’engagement mémoire est mesuré sur Windows et vaut `0` sur les autres systèmes.

## Architecture

- `server.js` expose les pages, les ressources et l’API du musée avec `node:http`. L’interface HTML, CSS et JavaScript est dans `src/public`.
- `catalogue.js` initialise une base SQLite en mémoire avec les salles, pièces, étiquettes et avis. `museum.js` assemble les données des visites.
- `guide.js` expose un service HTTP de médiation locale. Il répond aux demandes de commentaire et de parcours avec des récits déterministes et une latence simulée. La visite fonctionne hors ligne.
- `instrumentation.js` expose `GET /__metrics` et `POST /__metrics/reset` pour les échanges HTTP, les requêtes SQL et le temps CPU du serveur.
- `generate_art.py` régénère les illustrations PNG avec la bibliothèque standard. La police locale DM Sans est distribuée sous [licence SIL OFL](https://raw.githubusercontent.com/google/fonts/main/ofl/dmsans/OFL.txt).
