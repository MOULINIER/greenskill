# Règles GreenSkill

| ID | Titre | Cat. | Sév. | Détection | Langues |
|---|---|---|---|---|---|
| [GS101](rules/cpu.md#gs101) | Concaténation de chaînes dans une boucle | cpu | major | static | cs,go,java,js,php,py,rs,ts |
| [GS102](rules/cpu.md#gs102) | Recherche linéaire répétée dans une boucle | cpu | major | static | cs,go,java,js,php,py,rs,ts |
| [GS103](rules/cpu.md#gs103) | Construction de regex dans une boucle | cpu | major | static | cs,go,java,js,php,py,ts |
| [GS104](rules/cpu.md#gs104) | Calcul invariant coûteux dans la condition de boucle | cpu | major | heuristic | cs,go,java,js,php,rs,ts |
| [GS105](rules/cpu.md#gs105) | Jointure par boucles imbriquées | cpu | major | static | cs,go,java,js,php,py,rs,ts |
| [GS106](rules/cpu.md#gs106) | Tri complet pour extraire un extrême | cpu | major | static | cs,go,java,js,php,py,rs,sql,ts |
| [GS107](rules/cpu.md#gs107) | Énumérations multiples et matérialisation LINQ/Stream | cpu | major | static | cs,java |
| [GS108](rules/cpu.md#gs108) | Exceptions comme contrôle de flux répétitif | cpu | major | heuristic | cs,java,py |
| [GS109](rules/cpu.md#gs109) | Boxing en boucle chaude | cpu | major | heuristic | cs,java |
| [GS110](rules/cpu.md#gs110) | Objet coûteux instancié dans une boucle | cpu | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS111](rules/cpu.md#gs111) | Récursion sur sous-problèmes répétés | cpu | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS113](rules/cpu.md#gs113) | Copie profonde répétée d’objets | cpu | major | heuristic | js,py,ts |
| [GS114](rules/cpu.md#gs114) | Accumulation par recopie de collection | cpu | major | static | js,py,ts |
| [GS115](rules/cpu.md#gs115) | Retrait ou insertion répétée en tête de liste | cpu | major | static | java,js,py,ts |
| [GS201](rules/memory.md#gs201) | Lecture complète d’un flux volumineux | memory | major | static | cs,go,java,js,php,py,rs,ts |
| [GS202](rules/memory.md#gs202) | Capacité connue mais collection sous-dimensionnée | memory | major | heuristic | cs,go,java,rs |
| [GS203](rules/memory.md#gs203) | Matérialisation d’un intermédiaire inutile | memory | major | static | cs,java,js,py,ts |
| [GS204](rules/memory.md#gs204) | Cache ou abonnements sans borne | memory | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS205](rules/memory.md#gs205) | Rétention de données sans limite | memory | major | llm | cs,go,java,js,php,py,rs,sql,ts |
| [GS301](rules/io.md#gs301) | Relecture d’un fichier invariant | io | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS302](rules/io.md#gs302) | E/S unitaires sans tampon | io | major | static | cs,go,java,py,rs |
| [GS303](rules/io.md#gs303) | E/S synchrone dans un contexte asynchrone | io | major | heuristic | cs,js,py,ts |
| [GS304](rules/io.md#gs304) | Logs fréquents ou formatés avant filtrage | io | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS401](rules/network.md#gs401) | Appels HTTP unitaires dans une boucle | network | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS402](rules/network.md#gs402) | Attentes séquentielles indépendantes | network | major | heuristic | cs,js,py,ts |
| [GS403](rules/network.md#gs403) | Appel distant récurrent sans cache | network | major | llm | cs,go,java,js,php,py,rs,ts |
| [GS404](rules/network.md#gs404) | Client HTTP ou pool recréé par appel | network | major | heuristic | cs,go,java,js,py |
| [GS405](rules/network.md#gs405) | Sondage réseau trop fréquent | network | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS406](rules/network.md#gs406) | Réponse API surdimensionnée | network | major | llm | cs,go,java,js,php,py,rs,ts |
| [GS407](rules/network.md#gs407) | Compression HTTP et cache client absents | network | major | heuristic | cs,java,js,php,py,ts |
| [GS408](rules/network.md#gs408) | Télémétrie émise échantillon par échantillon | network | major | llm | cs,go,java,js,php,py,rs,ts |
| [GS501](rules/db.md#gs501) | Requêtes SQL ou relations ORM dans une boucle | db | major | heuristic | cs,go,java,js,php,py,rs,sql,ts |
| [GS502](rules/db.md#gs502) | Projection SQL trop large | db | major | static | cs,go,java,js,php,py,rs,sql,ts |
| [GS503](rules/db.md#gs503) | Filtre ou agrégat déplacé vers l’application | db | major | heuristic | cs,go,java,js,php,py,rs,sql,ts |
| [GS504](rules/db.md#gs504) | Insertions unitaires sans lot ni transaction | db | major | heuristic | cs,go,java,js,php,py,rs,sql,ts |
| [GS505](rules/db.md#gs505) | Liste de résultats sans limite | db | major | heuristic | cs,go,java,js,php,py,rs,sql,ts |
| [GS506](rules/db.md#gs506) | Prédicat non exploitable par un index ordinaire | db | major | heuristic | sql |
| [GS507](rules/db.md#gs507) | Connexion à la base sans réutilisation | db | major | heuristic | cs,go,java,js,php,py,rs,ts |
| [GS508](rules/db.md#gs508) | Tri aléatoire complet ou comptage pour tester l’existence | db | major | heuristic | sql |
| [GS509](rules/db.md#gs509) | Index absent sur une requête fréquente | db | major | heuristic | sql |
| [GS510](rules/db.md#gs510) | Traitement SQL ligne par ligne | db | major | heuristic | sql |
| [GS511](rules/db.md#gs511) | Chargement et suivi ORM disproportionnés | db | major | heuristic | cs,java,php,py |
| [GS601](rules/frontend.md#gs601) | Images web non adaptées à l’affichage | frontend | major | heuristic | html,js,ts |
| [GS602](rules/frontend.md#gs602) | Import complet d’une dépendance lourde | frontend | major | heuristic | js,ts |
| [GS603](rules/frontend.md#gs603) | Vidéo ou animation chargée sans action | frontend | major | heuristic | css,html |
| [GS604](rules/frontend.md#gs604) | Mutations DOM et mesures de layout entrelacées | frontend | major | heuristic | js,ts |
| [GS605](rules/frontend.md#gs605) | Effet React réexécuté à chaque rendu | frontend | major | heuristic | js,ts |
| [GS606](rules/frontend.md#gs606) | Polices web trop volumineuses | frontend | major | heuristic | css,html |
| [GS607](rules/frontend.md#gs607) | Événements haute fréquence traités sans régulation | frontend | major | heuristic | js,ts |
| [GS609](rules/frontend.md#gs609) | Scripts tiers chargés sans nécessité | frontend | major | heuristic | html |
| [GS610](rules/frontend.md#gs610) | Animation CSS continue ou coûteuse pour le layout | frontend | major | heuristic | css |
| [GS611](rules/frontend.md#gs611) | Assets lourds conservés ou distribués | frontend | major | heuristic | css,html |
| [GS612](rules/frontend.md#gs612) | Scripts bloquants ou packs CSS complets | frontend | major | heuristic | html |
| [GS701](rules/idle.md#gs701) | Attente active sur une condition | idle | major | static | cs,go,java,js,php,py,rs,ts |
| [GS702](rules/idle.md#gs702) | Intervalle actif sans nettoyage ou hors visibilité | idle | major | heuristic | js,ts |
| [GS703](rules/idle.md#gs703) | Création d’un thread par tâche | idle | major | heuristic | cs,java,py |
| [GS704](rules/idle.md#gs704) | Capteurs actifs en continu ou précision excessive | idle | major | heuristic | js,ts |
| [GS801](rules/infra.md#gs801) | Image de conteneur inutilement lourde | infra | major | heuristic | docker |
| [GS802](rules/infra.md#gs802) | Configuration de développement active en production | infra | major | heuristic | cs,docker,go,java,js,php,py,rs,ts |
| [GS901](rules/ai.md#gs901) | Appels IA multipliés ou budget de génération excessif | ai | major | llm | js,py,ts |
| [GS902](rules/ai.md#gs902) | Résultats IA stables recalculés | ai | major | llm | js,py,ts |

py Python · js JavaScript · ts TypeScript · cs C# · rs Rust · docker Dockerfile
