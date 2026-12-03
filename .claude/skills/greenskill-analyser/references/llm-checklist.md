# Checklist de revue LLM - ce que le scanner ne voit pas

Le scanner trouve les motifs **locaux** (une boucle, un appel). Cette checklist couvre les défauts
**d'architecture** qui demandent de comprendre le flux de l'application. Règle d'or : on ne lit pas
le dépôt, on **cherche** (Grep/Glob avec les motifs ci-dessous), puis on lit seulement les zones trouvées.

Pour chaque point : motifs à chercher → question à se poser → correction type → preuve attendue.
Rapporter sous l'ID indiqué (`detection = llm`) ou `LLM-<thème>` s'il n'y en a pas.

## 1. Requêtes et données (back-end)

**Chemin chaud d'abord.** Identifier les handlers HTTP (`app.get(`, `@app.route`, `@GetMapping`,
`MapGet(`, `router.`, `http.HandleFunc`, `do_GET`) : c'est là que chaque défaut est multiplié par le trafic.
Un script d'admin lancé une fois par mois ne mérite pas de correction.

| Thème | Chercher | Question | Correction type |
|---|---|---|---|
| N+1 inter-fonctions (GS501/GS401) | une fonction qui fait 1 requête/appel, appelée depuis une boucle **dans un autre fichier** | le scanner ne voit que la boucle locale : suivre les appelants (`Grep nomFonction`) | requête `IN (…)`/JOIN, endpoint batch, préchargement en dict |
| Chargement ORM (GS511) | `lazy`, `Include(`, `select_related`, `prefetch_related`, `FetchType`, `.ToList()` | accès à une relation dans une boucle de rendu/sérialisation ? lecture seule avec suivi de modifications ? | `Include`/`select_related`/`JOIN FETCH`, `AsNoTracking()`, projection DTO |
| Sur-récupération (GS406/GS505) | `SELECT *`, `findAll()`, `.all()`, `fetch(` sans `limit`/`page` | la vue n'affiche-t-elle que 20 éléments / 3 champs ? | pagination (curseur > offset), projection de colonnes, `?fields=` |
| Agrégation côté appli (GS503) | `len(`, `.length`, `.Count()`, `sum(`, `max(` sur un résultat de requête | la base peut-elle compter/sommer ? | `COUNT`/`SUM`/`GROUP BY` en SQL |
| Index manquant (GS509) | colonnes des `WHERE`/`JOIN`/`ORDER BY` vs `CREATE INDEX` du schéma | requête fréquente sur colonne non indexée ? | `CREATE INDEX` (et le justifier par la requête) |
| Cache absent (GS403/GS902) | appels vers API météo/houle, géocodage, IA, calculs lourds déterministes | la même entrée est-elle redemandée à chaque requête ? quelle fraîcheur est vraiment nécessaire ? | cache mémoire borné + TTL (`lru_cache`, `Map` + date, `IMemoryCache`), ETag côté client |
| Croissance non bornée (GS204/GS205) | `cache = {}`, `[]` globaux, `push(` sans purge, tables de télémétrie sans purge | qu'est-ce qui borne la taille ? combien de temps garde-t-on les données brutes ? | LRU/TTL, rétention + agrégats (min/max/moy par minute), purge planifiée |
| Exports (GS201) | export CSV/JSON/PDF des sessions, `fetchall()`, `readFile` puis `split` | tout est-il chargé en mémoire avant d'écrire ? | streaming (générateur, curseur, `pipe`, `yield`), écriture par lots |

## 2. Réseau et API

| Thème | Chercher | Question | Correction type |
|---|---|---|---|
| Polling (GS405/GS702) | `setInterval(`, `setTimeout(` récursif, `while True:` + `sleep`, `Timer` | fréquence vs fréquence réelle de changement des données ? continue onglet caché ? | SSE/WebSocket, ETag/`If-None-Match` + 304, backoff, pause sur `visibilitychange` |
| Télémétrie bavarde (GS408) | envoi par échantillon (`fetch`/`post` dans le callback capteur) | 1 requête par mesure ? précision utile ? | lot de N mesures ou toutes les T s, sous-échantillonnage, delta, seuil de variation |
| Capteurs (GS704) | `watchPosition`, `enableHighAccuracy`, `devicemotion`, `DeviceOrientation` | précision GPS nécessaire en continu ? écoute arrêtée hors usage ? | `maximumAge`, précision basse par défaut, `clearWatch`, écoute à la demande |
| Compression/cache HTTP (GS407) | création du serveur (`createServer`, `express()`, `app.UseStaticFiles`, `send_file`) | gzip/brotli ? `Cache-Control`/`ETag` sur statiques et réponses stables ? | middleware compression, `Cache-Control: max-age` + fingerprint des assets, 304 |
| Clients réseau (GS404/GS507) | `new HttpClient`, `requests.get` sans `Session`, `connect(` par requête | connexion/TLS recréée à chaque appel ? | client/pool partagé (singleton, `IHttpClientFactory`, `Session`, pool BDD) |
| Formats | JSON verbeux répété, images base64 dans du JSON | payload réductible ? | champs utiles seulement, binaire/fichier séparé, compression |

## 3. Front-end

| Thème | Chercher | Question | Correction type |
|---|---|---|---|
| Images (GS601/GS611) | `<img`, `background-image`, fichiers `.png/.jpg` > 200 Ko | taille affichée vs taille servie ? hors écran ? | `loading="lazy"`, `width`/`height`, `srcset`, WebP/AVIF, redimensionnement |
| Rendu (GS604/GS605) | `innerHTML +=`, `appendChild` en boucle, `useEffect` sans deps, re-render global à chaque tick | combien de reflows par mise à jour ? | `DocumentFragment`, rendu par diff, mise à jour ciblée, deps correctes, `requestAnimationFrame` |
| Listes longues | rendu de milliers d'éléments (catalogue du musée, historique de sessions) | l'utilisateur voit-il tout ? | pagination, virtualisation, chargement progressif |
| Dépendances (GS602/GS609/GS612) | `import moment`, `import _ from 'lodash'`, CDN multiples, trackers, `<script>` sans `defer` | utile en entier ? | API natives (`Intl`, `Array`), imports ciblés, `defer`, retirer les trackers |
| Animations/médias (GS603/GS610) | `autoplay`, `.gif`, `animation: … infinite`, animation de `top/left/width` | apporte-t-elle de la valeur ? | `transform/opacity`, `prefers-reduced-motion`, vidéo à la demande |

## 4. IA / LLM (GS901/GS902)

Chercher `openai`, `anthropic`, `messages.create`, `chat.completions`, `generate(`, `embeddings`.
Questions : appel dans une boucle ? même prompt répété (cache) ? `max_tokens` borné ? modèle
surdimensionné pour une tâche de classification/extraction ? contexte renvoyé en entier à chaque tour ?
Correction : lot, cache par hash du prompt, `max_tokens`, petit modèle, prompt caching, règle
déterministe quand elle suffit.

## 5. Complexité inter-fonctions et chemins chauds

- Une fonction O(n) appelée dans une boucle d'une autre fonction → O(n²) invisible localement
  (`Grep` le nom de la fonction pour trouver ses appelants).
- Recalcul identique à chaque requête (classement, statistiques, configuration relue, template recompilé) →
  calcul au démarrage, ou à l'écriture, ou mis en cache avec invalidation.
- Travail fait pour rien : tri de données déjà triées, conversion aller-retour (objet → JSON → objet),
  journalisation de payloads entiers.

## 6. Infra et build (GS801/GS802)

`Dockerfile` (image de base lourde, pas de multi-stage), `DEBUG=True`, `NODE_ENV` absent, sourcemaps
servies, logs en niveau `debug` en production.

## 7. Natif et temps réel (C, C++, Rust, moteurs de jeu, embarqué)

**Chemin chaud d'abord.** Localiser la boucle de frame (`while (!glfwWindowShouldClose`, `SDL_PollEvent`,
`tick(`, `update(`, `render(`, `draw(`, `step(`, `fixedUpdate`), les callbacks temps réel (audio, réseau,
interruptions) et les passes de rendu/physique. Un coût négligeable à l'initialisation devient critique
à 60-144 Hz ou sur batterie.

| Thème | Chercher (`Grep`) | Question | Correction type |
|---|---|---|---|
| Allocations tas par frame (LLM-alloc) | `\bnew\s+`, `\bmalloc\s*\(`, `\bcalloc\s*\(`, `make_shared`, `make_unique`, `std::vector<`, `std::string\s+\w+`, `Vec::new`, `String::from`, `format!\(`, `Box::new` dans la boucle de frame | alloue-t-on et libère-t-on à chaque image / itération ? fragmentation ou pression allocateur ? | buffers membres réutilisés (`clear()` conserve la capacité), arène/pool par frame, `std::string_view` / `&str`, tableau pile (`std::array` / `SmallVec`) |
| Copies inutiles (LLM-copy) | `std::(vector\|string\|map\|unordered_map\|shared_ptr)\s+[a-zA-Z_]` (paramètres sans `&`), `for\s*\(\s*(const\s+)?auto\s+[a-zA-Z_]`, `\.clone\(\)`, `\.to_vec\(\)`, `\.to_string\(\)`, `\.to_owned\(\)` en boucle | objet lourd copié à chaque appel ou itération ? compteur atomique `shared_ptr` incrémenté en boucle ? | `const T&`, `const auto&`, `std::span` / `std::string_view`, emprunts Rust `&[T]` / `&str` / `Cow`, `std::move` |
| Conteneurs inadaptés (LLM-container) | `std::map<`, `std::set<`, `std::list<`, `push_back\|emplace_back` sans `reserve\(`, `\.erase\(` dans une boucle sur `vector`, `Vec::remove\(` en boucle | besoin réel d'ordre trié ? cache-misses sur nœuds chaînés ? réallocations répétées ou décalages O(n²) ? | `std::unordered_map` / table plate (`flat_hash_map`, `FxHashMap`), `std::vector` contigu au lieu de `std::list`, `reserve()` / `Vec::with_capacity()`, idiome erase-remove / `swap_remove` / `retain` |
| E/S et logs à chaud (GS301/GS302/GS304) | `std::endl`, `std::cout`, `std::cerr`, `printf\(`, `fprintf\(`, `SPDLOG_`, `std::ifstream`, `fopen\(`, `println!`, `eprintln!`, `File::create` sans `BufWriter` | flush système à chaque ligne (`std::endl`) ? log ou lecture fichier exécuté à chaque frame ? verrou stdout pris par élément ? | `'\n'` au lieu de `std::endl`, désactiver/échantillonner les logs par frame, précharger hors boucle, `stdout().lock()` + `BufWriter` en Rust |
| Synchronisation CPU/GPU et verrous (LLM-sync) | `vkQueueWaitIdle`, `vkDeviceWaitIdle`, `vkWaitForFences`, `glFinish`, `glFlush`, `glReadPixels`, `std::mutex`, `lock_guard`, `unique_lock`, `\.lock\(\)`, `Arc::clone` en boucle | le CPU attend-il la fin du GPU à chaque frame (stall pipeline) ? verrou acquis par élément ? churn atomique `Arc` ? | frames en vol (double/triple buffering, fence par frame-in-flight sans `WaitIdle`), staging asynchrone, verrouiller par lot ou données locales au thread, passer `&T` au lieu de cloner `Arc` |
| Attente active et polling (GS701/LLM-idle) | `while\s*\(\s*!?\w+\s*\)\s*(\{\s*\}\|;)`, `sleep_for`, `usleep\(`, `Sleep\(`, `glfwPollEvents`, `SDL_PollEvent`, `VK_PRESENT_MODE_IMMEDIATE_KHR`, `glfwSwapInterval\s*\(\s*0` | spin CPU à 100 % ? boucle de rendu non bornée sans vsync ou active quand la fenêtre est minimisée ? | `std::condition_variable` / futex / événements bloquants (`glfwWaitEvents` fenêtre minimisée), activer vsync (`FIFO`/`MAILBOX`) ou plafonner les FPS |
| Gaspillage GPU / rendu (LLM-gpu) | `vkCmdBindPipeline`, `vkCmdBindDescriptorSets`, `glUseProgram`, `glBindTexture`, `glBufferData`, `vkMapMemory`, `memcpy` dans la boucle de rendu | changements d'état redondants ? buffers statiques renvoyés au GPU chaque frame ? géométrie hors champ ou lointaine rendue sans culling/LOD ? overdraw important ? | trier les draw calls par pipeline/matériau, dirty flag sur les buffers (upload seulement si modifié), frustum culling, LOD, tri front-to-back / depth pre-pass |
| Threads créés par tâche (GS703) | `std::thread\s*\(`, `pthread_create`, `std::async`, `thread::spawn` dans une boucle ou par requête/frame | coût de création/destruction noyau répété ? sursouscription CPU ? | thread pool persistant / job system (`rayon`, pool borné au nombre de cœurs) |
| Drapeaux de build et profil (GS802/LLM-build) | `CMAKE_BUILD_TYPE`, `-O0`, `-O2`, `-O3`, `-flto`, `\[profile\.release\]`, `VK_LAYER_KHRONOS_validation` | mesure ou déploiement en build Debug ? optimisations/LTO absents ? couches de validation actives en release ? | compiler et mesurer en Release (`-O2`/`-O3` + LTO, `cargo build --release` avec `lto = "thin"`), désactiver les layers de validation et asserts coûteux hors Debug |

**Comment mesurer en natif / temps réel** (ne jamais mesurer un binaire Debug) :
- **CPU et compteurs matériels** : `perf stat <cmd>` (cycles, instructions, IPC, `cache-misses`, `branch-misses`),
  `perf record -g <cmd> && perf report` (Linux), `cargo flamegraph` (Rust).
- **Allocations et pic mémoire** : `heaptrack <cmd>`, `valgrind --tool=massif <cmd>` (courbe tas),
  `/proc/self/status` (`VmHWM` pic RSS, `VmRSS`).
- **Benchmarks CLI reproductibles** : `hyperfine` ou `greenbench.py cmd` sur des binaires Release à sortie
  identique vérifiée.
- **Temps réel / GPU / frame time** : **Tracy** (zones CPU/GPU frame par frame, comptage des allocations) et
  **RenderDoc** (capture d'une frame : nombre de draw calls, binds redondants, uploads buffers, overdraw).

## Ce qu'on ne signale PAS

- Code froid (initialisation, script ponctuel, test) sauf coût démesuré.
- N borné et petit (3 éléments, menu, configuration).
- Micro-optimisation sans gain mesurable qui dégrade la lisibilité (ex. `+=` sur chaînes en V8 : le
  moteur l'optimise - vérifier la note « mythe » de la fiche de règle avant d'affirmer un gain).
