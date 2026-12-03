# Corrections GreenSkill · C++

- **GS101**. Remplacer `s = s + fragment` par `s += fragment` ou `s.append(fragment)` si la chaîne accumule le résultat. Ces ajouts ont un coût amorti proportionnel à la taille du fragment.
- **GS102**. Utiliser un `std::unordered_set` pour les tests d'appartenance répétés. Conserver l'ordre ou la position si le résultat de `std::find` ou de `std::ranges::find` en dépend.
- **GS103 et GS202**. Construire un `std::regex` à motif invariant hors de la boucle. Réserver la capacité d'un `std::vector` avant les insertions si le nombre d'éléments à produire est connu.
- **GS201 et GS301**. Parcourir le flux avec `std::getline` ou lire par blocs. Déplacer la lecture invariante ou l'ouverture en ajout avant la boucle.
- **GS401, GS405 et GS501**. Regrouper les requêtes HTTP ou SQL quand le service le permet. Pour un suivi HTTP, utiliser des notifications ou espacer les requêtes. En SQLite, le parcours successif des lignes d'un résultat peut rester en flux.

Les motifs reconnus et les exemples se vérifient via la matrice `greenscan --list-rules` et le corpus C++.
