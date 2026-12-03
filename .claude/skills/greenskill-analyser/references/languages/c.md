# Corrections GreenSkill · C

- **GS102**. Indexer le texte si plusieurs motifs sont recherchés par `strstr` dans le même texte volumineux. Une table de hachage convient aux clés exactes.
- **GS201 et GS301**. Lire un relevé de taille variable avec `fgets` ou `fread` par blocs bornés. Sortir `fopen` de la boucle si le chemin et le contenu sont invariants. Avec des blocs, conserver le fragment d'enregistrement entre deux lectures.
- **GS401 et GS405**. Regrouper les transferts libcurl si le service fournit une API par lots. Pour un suivi périodique, préférer une notification, ou espacer les requêtes avec un délai progressif.
- **GS501**. Regrouper les requêtes SQLite, libpq ou MySQL avec des paramètres. Boucler sur `sqlite3_step` pour parcourir les lignes d'une seule exécution est approprié.

Les motifs reconnus et les exemples se vérifient via la matrice `greenscan --list-rules` et le corpus C.
