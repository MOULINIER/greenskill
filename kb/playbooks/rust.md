# Corrections GreenSkill : rust

Fiche chargée à l'étape 5 (correction avec preuve) pour le Rust. Une correction minimale à la fois, comportement identique, gain mesuré (toujours en `--release`).

## Corrections idiomatiques

| Motif coûteux | Avant | Après |
|---|---|---|
| `.clone()`/`.to_vec()`/`.to_string()`/`format!` en boucle | `for x in &items { let s = x.name.clone(); use_it(&s); }` | `for x in &items { use_it(&x.name); }` ; écrire dans un tampon réutilisé (`write!(buf, ...)` après `buf.clear()`) plutôt que `format!` par tour |
| `collect()` puis itération | `let v: Vec<_> = it.map(f).collect(); for x in v { g(x); }` | `for x in it.map(f) { g(x); }` (pas de `Vec` intermédiaire) |
| `Vec`/`String` sans capacité | `let mut v = Vec::new(); for ... { v.push(x); }` | `let mut v = Vec::with_capacity(n);` (`String::with_capacity`, `reserve`) |
| `println!` par élément | `for x in &xs { println!("{x}"); }` | `let mut w = BufWriter::new(std::io::stdout().lock()); for x in &xs { writeln!(w, "{x}")?; }` (flush à la fin) |
| `Regex::new` en boucle | `for l in lines { if Regex::new(r"^\d+$")?.is_match(l) {..} }` | `static RE: LazyLock<Regex> = LazyLock::new(\|\| Regex::new(r"^\d+$").unwrap());` (ou `OnceLock`) |
| `Mutex` verrouillé par élément | `for x in xs { shared.lock().unwrap().push(x); }` | Verrouiller une fois : `let mut g = shared.lock().unwrap(); for x in xs { g.push(x); }` ; ou accumuler en local puis `extend` |
| Churn de `Arc::clone` | `for _ in 0..n { let a = Arc::clone(&cfg); work(a); }` | Passer `&Config` aux fonctions synchrones ; ne cloner l'`Arc` qu'au passage de frontière de thread/tâche |
| `Box<dyn Trait>` en boucle chaude | `let v: Vec<Box<dyn Shape>>` parcouru des millions de fois | Seulement si mesuré : générique (`impl Trait`/`T: Trait`), ou `enum` des variantes |
| `HashMap` SipHash par défaut | `HashMap<u64, V>` en chemin chaud | Seulement si mesuré : `rustc_hash::FxHashMap` ou `ahash::AHashMap` (clés non hostiles) |
| Client HTTP par requête | `for u in urls { reqwest::Client::new().get(u).send().await?; }` | Un `Client` créé une fois (il contient le pool de connexions), cloné au besoin (clone bon marché, `Arc` interne) |

## Async (tokio)

- Appel bloquant dans une tâche async : `std::fs::read`, `std::thread::sleep`, calcul long ou `Mutex` std tenu au-delà d'un `await` bloquent un thread worker.
  Avant : `std::thread::sleep(Duration::from_secs(1));`
  Après : `tokio::time::sleep(Duration::from_secs(1)).await;` ; `tokio::fs::read(..).await` ; `tokio::task::spawn_blocking(|| calcul())` pour le CPU lourd ou les API bloquantes.
- Sondage en boucle `sleep` : préférer `tokio::sync::Notify`, un canal (`mpsc`/`watch`) ou l'événement natif.

## Profil release

```toml
[profile.release]
lto = "fat"          # ou "thin" pour compiler plus vite
codegen-units = 1
panic = "abort"      # seulement si aucun catch_unwind / test de panique n'en dépend
```

Ajouter `RUSTFLAGS="-C target-cpu=native"` seulement pour un binaire exécuté sur la machine de build.

## Quand NE PAS corriger

- `.clone()` nécessaire pour passer la propriété (thread, `'static`, stockage) ou pour lever un conflit d'emprunt sur chemin froid : ne pas contorsionner le code.
- `Arc`/`Rc` : cloner un pointeur est peu coûteux ; ne pas multiplier les lifetimes pour l'éviter hors boucle chaude.
- `collect()` utile quand on a besoin de la taille, d'un second passage, ou pour libérer l'emprunt de la source.
- `with_capacity` surdimensionné gaspille de la mémoire ; ne l'utiliser que pour une taille connue ou bornée.
- `Box<dyn>` : bon choix pour un ensemble ouvert de types hors boucle chaude ; le monomorphisme grossit le binaire.
- FxHash/ahash : non résistants au hash-flooding, à éviter sur des clés venant d'un attaquant. Aucune raison de changer sans mesure.
- Mesures en build debug : sans valeur (le debug est 10 à 100 fois plus lent). Ne jamais conclure sans `--release`.
- `println!` sur un terminal interactif ou un outil dont la sortie doit apparaître immédiatement : garder le flush par ligne.
- `panic = "abort"` change le comportement des panics : éviter si le code les attrape.

## Vérifier et mesurer

- Toujours `cargo build --release` (ou `cargo bench` avec `criterion` / `divan`) ; comparer avant/après avec le même profil.
- Temps et énergie : `hyperfine --warmup 3 'target/release/app in.dat'` ; `perf stat -e task-clock,cycles,instructions,cache-misses target/release/app` (énergie RAPL : `-e power/energy-pkg/` si disponible).
- Profil CPU : `cargo flamegraph` ou `perf record -g`. Allocations : `heaptrack target/release/app`, `valgrind --tool=massif`, ou `dhat` (crate `dhat`) pour le nombre d'allocations par site.
- Garder le comportement : `cargo test` (y compris en release), `cargo clippy -- -W clippy::perf` (signale `clone` inutile, `collect` superflu, etc.), comparaison de sortie. Sanitizers (nightly) : `RUSTFLAGS="-Zsanitizer=address"` ou Miri (`cargo miri test`) si du `unsafe` est touché.
- Rendu GPU (wgpu, vulkano) : RenderDoc pour les uploads et attentes, Tracy (crate `tracy-client`) pour les zones par frame ; privilégier `PresentMode::Fifo` (vsync) plutôt que `Immediate`.

