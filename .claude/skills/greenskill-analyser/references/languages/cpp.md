# Corrections GreenSkill : cpp

Fiche chargée à l'étape 5 (correction avec preuve) pour le C++ (C++17 et plus). Une correction minimale à la fois, comportement identique, gain mesuré.

## Copies et allocations

| Motif coûteux | Avant | Après |
|---|---|---|
| Passage par valeur de `vector`/`string`/`map`/`function`/`shared_ptr` | `void f(std::vector<int> v);` | `void f(const std::vector<int>& v);` (lecture seule : `std::span<const int>` / `std::string_view`) |
| `for` par valeur | `for (auto x : items)` (copie chaque élément) | `for (const auto& x : items)` |
| `reserve` manquant | `for (...) out.push_back(x);` | `out.reserve(n);` avant la boucle |
| `std::endl` en boucle (flush à chaque ligne) | `out << x << std::endl;` | `out << x << '\n';` (un `flush` à la fin) |
| `s = s + x` | `s = s + part;` (nouvelle chaîne à chaque tour) | `s += part;` après `s.reserve(total)` |
| `std::regex` construit en boucle | `if (std::regex_match(l, std::regex(R"(\d+)")))` | `static const std::regex re(R"(\d+)");` hors boucle (ou parsing manuel / `std::from_chars` si chemin chaud : `std::regex` est lent) |
| `shared_ptr` copié (compteur atomique) | `void f(std::shared_ptr<T> p);` | `void f(const T& t);` ou `const std::shared_ptr<T>&` si la propriété est nécessaire |
| Retrait au milieu d'un vecteur en boucle (O(n²)) | `for (...) v.erase(it);` | `v.erase(std::remove_if(v.begin(), v.end(), pred), v.end());` (C++20 : `std::erase_if(v, pred)`) |
| `std::map` sans besoin d'ordre | `std::map<K, V> m;` | `std::unordered_map<K, V> m; m.reserve(n);` |
| `std::list` | `std::list<T> l;` | `std::vector<T>` (localité du cache) ; `std::deque` pour insertions en tête |

## Boucles de jeu et de rendu (par frame)

- Aucune allocation par frame : `new`, `make_shared`, `std::vector` ou `std::string` temporaire dans `update`/`render`.
  Avant : `std::vector<Vertex> tmp; for (...) tmp.push_back(v); draw(tmp);`
  Après : membre réutilisé, `tmp.clear();` (conserve la capacité), ou arène par frame / `std::pmr::monotonic_buffer_resource` remise à zéro chaque frame.
- Ne pas téléverser un buffer inchangé : garder un indicateur "dirty" (ou une version) et n'appeler `glBufferSubData`/`vkCmdCopyBuffer`/`memcpy` que si la donnée a changé ; préférer un ring buffer de buffers par frame en vol.
- Synchronisation GPU par frame : supprimer `vkQueueWaitIdle`, `vkDeviceWaitIdle`, `glFinish` et les attentes de fence immédiates après la soumission. Utiliser 2 ou 3 frames en vol avec une fence par frame, attendue seulement avant de réutiliser les ressources de cette frame.
- Cadence non limitée : `VK_PRESENT_MODE_IMMEDIATE_KHR` (ou vsync désactivé) fait tourner CPU et GPU à fond. Préférer `FIFO` (vsync, le plus sobre) ou `MAILBOX` si la latence compte ; sinon limiter les FPS (par exemple 60) ou dormir jusqu'à la prochaine frame.

## Concurrence et attente

| Motif coûteux | Avant | Après |
|---|---|---|
| Thread créé par tâche | `for (t : tasks) std::thread([&]{ run(t); }).detach();` | Pool de threads fixe (`hardware_concurrency()`), file de tâches ; ou `std::for_each(std::execution::par, ...)` si mesuré |
| Sondage avec `sleep_for` | `while (!ready) std::this_thread::sleep_for(1ms);` | `std::condition_variable cv; cv.wait(lk, []{ return ready; });` (ou `std::latch`, `std::promise`/`future`) |
| Appel virtuel dans boucle très chaude | `for (...) shape->area();` | Seulement si mesuré : regrouper par type (boucle par type, appels devirtualisés), ou `final`, ou `std::variant` + `visit` |

## Quand NE PAS corriger

- `const&` sur un type trivial (`int`, `double`, pointeur, petit struct) : le passage par valeur est plus rapide. Sur un paramètre que la fonction copie de toute façon, garder par valeur + `std::move` (idiome "sink").
- Retour par valeur : NRVO/move le rendent gratuit, ne pas passer un paramètre de sortie.
- `reserve` quand la taille est inconnue et petite, ou sur chemin froid.
- `unordered_map` : plus lent que `map` ou un `vector` trié pour de petites collections, ou si l'ordre d'itération est observable (sortie, tests).
- `std::endl` volontaire sur `cerr`/journal avant crash ou sortie interactive.
- Appels virtuels : le compilateur devirtualise souvent (`final`, type connu, LTO/PGO). Ne pas casser une API pour un gain non mesuré.
- Le compilateur élide déjà beaucoup de copies (RVO, copy elision C++17) : lire le profil avant de réécrire.
- `shared_ptr` : ne pas le remplacer par un pointeur brut si la durée de vie est réellement partagée (risque d'usage après libération).
- Pool de threads : inutile pour quelques tâches longues et rares.

## Vérifier et mesurer

- Build release comme en prod : `-O2` ou `-O3`, `-DNDEBUG`, `-flto` ; CMake `-DCMAKE_BUILD_TYPE=Release`. Jamais de mesure en `-O0`/Debug.
- Temps et énergie : `hyperfine --warmup 3 './app bench'` ; `perf stat -e task-clock,cycles,instructions,cache-misses ./app` ; énergie RAPL via `perf stat -e power/energy-pkg/` si disponible.
- Profil CPU : `perf record -g ./app && perf report` ; allocations : `heaptrack ./app` (compte par site) ou `valgrind --tool=massif`.
- Rendu : Tracy (zones CPU/GPU par frame, allocations avec `TracyAlloc`), RenderDoc (une capture pour compter les uploads, barrières et attentes), `VK_LAYER_KHRONOS_validation`. Mesurer le temps de frame et l'utilisation CPU/GPU à FPS cadencés.
- Garder le comportement : `-fsanitize=address,undefined` (et `thread` pour la concurrence), tests existants, comparaison de sortie ou de captures d'image.
- Une correction de type `reserve`/`const&` doit montrer moins d'allocations (heaptrack) ou moins d'instructions (`perf stat`), sinon l'annuler.

## Règles détectées par le scanner

- **GS101**. Remplacer `s = s + fragment` par `s += fragment` ou `s.append(fragment)` si la chaîne accumule le résultat. Ces ajouts ont un coût amorti proportionnel à la taille du fragment.
- **GS102**. Utiliser un `std::unordered_set` pour les tests d'appartenance répétés. Conserver l'ordre ou la position si le résultat de `std::find` ou de `std::ranges::find` en dépend.
- **GS103 et GS202**. Construire un `std::regex` à motif invariant hors de la boucle. Réserver la capacité d'un `std::vector` avant les insertions si le nombre d'éléments à produire est connu.
- **GS201 et GS301**. Parcourir le flux avec `std::getline` ou lire par blocs. Déplacer la lecture invariante ou l'ouverture en ajout avant la boucle.
- **GS401, GS405 et GS501**. Regrouper les requêtes HTTP ou SQL quand le service le permet. Pour un suivi HTTP, utiliser des notifications ou espacer les requêtes. En SQLite, le parcours successif des lignes d'un résultat peut rester en flux.

Les motifs reconnus et les exemples se vérifient via la matrice `greenscan --list-rules` et le corpus C++.
