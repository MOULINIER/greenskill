# Règles GreenSkill

| ID | Titre | Cat. | Sév. | Détection | Langues |
|---|---|---|---|---|---|
| [GS101](rules/GS101.md) | Concaténation de chaînes dans une boucle | cpu | major | static | cs,go,java,js,php,py,rs,ts |
| [GS102](rules/GS102.md) | Recherche linéaire répétée dans une boucle | cpu | major | static | cs,go,java,js,php,py,rs,ts |
| [GS103](rules/GS103.md) | Construction de regex dans une boucle | cpu | major | static | cs,go,java,js,php,py,ts |
| [GS104](rules/GS104.md) | Calcul invariant coûteux dans la condition de boucle | cpu | major | heuristic | c,cpp,cs,go,java,js,php,rs,ts |
| [GS105](rules/GS105.md) | Jointure par boucles imbriquées | cpu | major | static | cs,go,java,js,php,py,rs,ts |
| [GS106](rules/GS106.md) | Tri complet pour extraire un extrême | cpu | major | static | cs,go,java,js,php,py,rs,sql,ts |
| [GS107](rules/GS107.md) | Énumérations multiples et matérialisation LINQ/Stream | cpu | major | static | cs,java |
| [GS108](rules/GS108.md) | Exceptions comme contrôle de flux répétitif | cpu | major | heuristic | cs,java,py |
| [GS109](rules/GS109.md) | Boxing en boucle chaude | cpu | major | heuristic | cs,java |
| [GS110](rules/GS110.md) | Objet coûteux instancié dans une boucle | cpu | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS111](rules/GS111.md) | Récursion sur sous-problèmes répétés | cpu | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS113](rules/GS113.md) | Copie profonde répétée d’objets | cpu | major | heuristic | js,py,ts |
| [GS114](rules/GS114.md) | Accumulation par recopie de collection | cpu | major | static | js,py,ts |
| [GS115](rules/GS115.md) | Retrait ou insertion répétée en tête de liste | cpu | major | static | java,js,py,ts |
| [GS117](rules/GS117.md) | Copie d'un conteneur en paramètre de lecture | cpu | major | heuristic | cpp |
| [GS118](rules/GS118.md) | Copie d'éléments non triviaux dans un range-for | cpu | major | heuristic | cpp |
| [GS120](rules/GS120.md) | Copie d'une valeur stable pour un simple emprunt en boucle | cpu | minor | static | rs |
| [GS121](rules/GS121.md) | Formatage dans une chaîne temporaire avant ajout en boucle | cpu | minor | static | rs |
| [GS122](rules/GS122.md) | Clone temporaire d'un Arc pour un simple emprunt en boucle | cpu | minor | static | rs |
| [GS123](rules/GS123.md) | Verrouillage en boucle d'un mutex accessible exclusivement | cpu | minor | static | rs |
| [GS201](rules/GS201.md) | Lecture complète d’un flux volumineux | memory | major | static | cs,go,java,js,php,py,rs,ts |
| [GS202](rules/GS202.md) | Capacité connue mais collection sous-dimensionnée | memory | major | heuristic | cs,go,java,rs |
| [GS203](rules/GS203.md) | Matérialisation d’un intermédiaire inutile | memory | major | static | cs,java,js,py,ts |
| [GS204](rules/GS204.md) | Cache ou abonnements sans borne | memory | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS205](rules/GS205.md) | Rétention de données sans limite | memory | major | llm | cs,go,java,js,php,py,rs,sql,ts |
| [GS206](rules/GS206.md) | Tampon agrandi par pas constant dans une boucle | memory | major | heuristic | c |
| [GS301](rules/GS301.md) | Relecture d’un fichier invariant | io | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS302](rules/GS302.md) | E/S unitaires sans tampon | io | major | static | cs,go,java,py,rs |
| [GS303](rules/GS303.md) | E/S synchrone dans un contexte asynchrone | io | major | heuristic | cs,js,py,ts |
| [GS304](rules/GS304.md) | Logs fréquents ou formatés avant filtrage | io | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS305](rules/GS305.md) | Vidage explicite d'un flux après chaque ligne | io | minor | heuristic | cpp |
| [GS401](rules/GS401.md) | Appels HTTP unitaires dans une boucle | network | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS402](rules/GS402.md) | Attentes séquentielles indépendantes | network | major | heuristic | cs,js,py,ts |
| [GS403](rules/GS403.md) | Appel distant récurrent sans cache | network | major | llm | cs,go,java,js,php,py,rs,ts |
| [GS404](rules/GS404.md) | Client HTTP ou pool recréé par appel | network | major | heuristic | cs,go,java,js,py |
| [GS405](rules/GS405.md) | Sondage réseau trop fréquent | network | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS406](rules/GS406.md) | Réponse API surdimensionnée | network | major | llm | cs,go,java,js,php,py,rs,ts |
| [GS407](rules/GS407.md) | Compression HTTP et cache client absents | network | major | heuristic | cs,java,js,php,py,ts |
| [GS408](rules/GS408.md) | Télémétrie émise échantillon par échantillon | network | major | llm | cs,go,java,js,php,py,rs,ts |
| [GS501](rules/GS501.md) | Requêtes SQL ou relations ORM dans une boucle | db | major | heuristic | cs,go,java,js,php,py,rs,sql,ts |
| [GS502](rules/GS502.md) | Projection SQL trop large | db | major | static | cs,go,java,js,php,py,rs,sql,ts |
| [GS503](rules/GS503.md) | Filtre ou agrégat déplacé vers l’application | db | major | heuristic | cs,go,java,js,php,py,rs,sql,ts |
| [GS504](rules/GS504.md) | Insertions unitaires sans lot ni transaction | db | major | heuristic | cs,go,java,js,php,py,rs,sql,ts |
| [GS505](rules/GS505.md) | Liste de résultats sans limite | db | major | heuristic | cs,go,java,js,php,py,rs,sql,ts |
| [GS506](rules/GS506.md) | Prédicat non exploitable par un index ordinaire | db | major | heuristic | sql |
| [GS507](rules/GS507.md) | Connexion à la base sans réutilisation | db | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS508](rules/GS508.md) | Tri aléatoire complet ou comptage pour tester l’existence | db | major | heuristic | sql |
| [GS509](rules/GS509.md) | Index absent sur une requête fréquente | db | major | heuristic | sql |
| [GS510](rules/GS510.md) | Traitement SQL ligne par ligne | db | major | heuristic | sql |
| [GS511](rules/GS511.md) | Chargement et suivi ORM disproportionnés | db | major | heuristic | cs,java,php,py |
| [GS601](rules/GS601.md) | Images web non adaptées à l’affichage | frontend | major | heuristic | html,js,ts |
| [GS602](rules/GS602.md) | Import complet d’une dépendance lourde | frontend | major | heuristic | js,ts |
| [GS603](rules/GS603.md) | Vidéo ou animation chargée sans action | frontend | major | heuristic | css,html |
| [GS604](rules/GS604.md) | Mutations DOM et mesures de layout entrelacées | frontend | major | heuristic | js,ts |
| [GS605](rules/GS605.md) | Effet React réexécuté à chaque rendu | frontend | major | heuristic | js,ts |
| [GS606](rules/GS606.md) | Polices web trop volumineuses | frontend | major | heuristic | css,html |
| [GS607](rules/GS607.md) | Événements haute fréquence traités sans régulation | frontend | major | heuristic | js,ts |
| [GS609](rules/GS609.md) | Scripts tiers chargés sans nécessité | frontend | major | heuristic | html |
| [GS610](rules/GS610.md) | Animation CSS continue ou coûteuse pour le layout | frontend | major | heuristic | css |
| [GS611](rules/GS611.md) | Assets lourds conservés ou distribués | frontend | major | heuristic | css,html |
| [GS612](rules/GS612.md) | Scripts bloquants ou packs CSS complets | frontend | major | heuristic | html |
| [GS701](rules/GS701.md) | Attente active sur une condition | idle | major | static | c,cpp,cs,go,java,js,php,py,rs,ts |
| [GS702](rules/GS702.md) | Intervalle actif sans nettoyage ou hors visibilité | idle | major | heuristic | js,ts |
| [GS703](rules/GS703.md) | Création d’un thread par tâche | idle | major | heuristic | cs,java,py |
| [GS704](rules/GS704.md) | Capteurs actifs en continu ou précision excessive | idle | major | heuristic | js,ts |
| [GS705](rules/GS705.md) | Attente GPU synchrone dans le rendu répété | idle | major | heuristic | c,cpp |
| [GS801](rules/GS801.md) | Image de conteneur inutilement lourde | infra | major | heuristic | docker |
| [GS802](rules/GS802.md) | Configuration de développement active en production | infra | major | heuristic | cs,docker,go,java,js,php,py,rs,ts |
| [GS901](rules/GS901.md) | Appels IA multipliés ou budget de génération excessif | ai | major | llm | js,py,ts |
| [GS902](rules/GS902.md) | Résultats IA stables recalculés | ai | major | llm | js,py,ts |

py Python · js JavaScript · ts TypeScript · cs C# · rs Rust · docker Dockerfile
