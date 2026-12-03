# Namib 121 · Cockpit de l’explorateur

Déclinaison du sujet national de la Nuit de l’Info 2026 qui reprend le scénario de 2018. Une personne traverse le désert du Namib en solitaire pendant 121 jours et suit son expédition depuis un cockpit portable.

## Utiliser le cockpit

Depuis la racine du dépôt, avec Python 3.14 et sa bibliothèque standard uniquement.

```powershell
py dataset/apps/explorateur/src/app.py
```

Le cockpit s’ouvre sur `http://127.0.0.1:8102`. Il affiche la progression entre Sesriem et Homeb, les conditions météo présentes et les prévisions des trois prochaines heures. Les relevés incluent la température, l’hygrométrie, le vent, le pouls, les charges du téléphone, de la radio et du panneau solaire, ainsi que l’état du robot CH2019. Les alertes signalent les rafales, les serpents détectés par le robot et la vigilance chaleur. Le bouton GPS permet de consulter séparément la position fournie par le navigateur.

Le matériel et ses seuils de charge peuvent être vérifiés avant une excursion. Le planning permet d’ajouter une tâche à un jour de mission et de la marquer comme terminée. La liaison avec Star Command affiche l’accusé de réception des relevés et donne accès au rapport de mission.

`--port 8122` change le port du cockpit. Une minute de mission vaut 60 secondes réelles par défaut. `--interval 2` accélère la simulation. Les données de mission et le planning sont conservés dans le dossier `data/` de la version lancée. `--data-dir CHEMIN` permet de choisir ce dossier. `--seed` règle la graine des capteurs simulés.

## Architecture

- `src/app.py` dessert l’API JSON et l’interface HTML, CSS et JavaScript avec `ThreadingHTTPServer`.
- `src/model.py` décrit l’itinéraire, les capteurs déterministes et les signaux de vigilance. `src/mission.py` pilote les acquisitions et assemble le cockpit.
- `src/store.py` relie la télémétrie, les excursions et le planning à SQLite.
- `src/services.py` héberge la météo et Star Command dans deux serveurs locaux sur des ports éphémères. Chaque service simule une latence et expose son nombre d’appels sur `/status`. Les ports figurent au démarrage.
- `src/instrumentation.py` relève les instructions SQL, les appels HTTP sortants, les octets des corps HTTP et le temps CPU du serveur. `GET /__metrics` lit les compteurs et `POST /__metrics/reset` ouvre une nouvelle fenêtre de mesure.

## Rejouer la mission

```powershell
py dataset/apps/explorateur/run_scenario.py
py dataset/apps/explorateur/run_scenario.py --src dataset/apps/explorateur/solution/src
```

Chaque exécution lance son propre cockpit, pilote deux heures de temps de mission et utilise un dossier de données temporaire. Elle effectue 40 consultations, cinq vérifications d’équipement et trois rapports, puis imprime une ligne JSON. Le checksum couvre les valeurs affichées, la tendance sur 24 relevés, les alertes, les rapports, les validations, le planning et les confirmations de Star Command.

Les octets mesurés correspondent aux corps HTTP échangés avec le cockpit. Le pic de mémoire engagée est celui du serveur sous Windows et vaut zéro sur les plateformes où cette mesure est indisponible.
