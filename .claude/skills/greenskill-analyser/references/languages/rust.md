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

## Règles détectées par le scanner

<!-- Généré par tools/build_kb.py depuis kb/rules/. -->

| Règle et contexte | Avant | Après |
|---|---|---|
| [GS101](../rules/cpu.md#gs101) Concaténation de chaînes dans une boucle | <code>let mut out = String::new();</code><br><code>for part in parts { out = format!(&quot;{out}{part}&quot;); }</code> | <code>let mut out = String::new();</code><br><code>for part in parts { out.push_str(part); }</code> |
| [GS102](../rules/cpu.md#gs102) Recherche linéaire répétée dans une boucle | <code>let hits: Vec&lt;_&gt; = items.iter().filter(&#124;x&#124; keys.contains(*x)).collect();</code> | <code>let key_set: std::collections::HashSet&lt;_&gt; = keys.iter().collect();</code><br><code>let hits: Vec&lt;_&gt; = items.iter().filter(&#124;x&#124; key_set.contains(*x)).collect();</code> |
| [GS104](../rules/cpu.md#gs104) Calcul invariant coûteux dans la condition de boucle | <code>let mut i = 0;</code><br><code>while i &lt; rows.iter().filter(&#124;row&#124; row.active).count() { emit(i); i += 1; }</code> | <code>let total = rows.iter().filter(&#124;row&#124; row.active).count();</code><br><code>for i in 0..total { emit(i); }</code> |
| [GS105](../rules/cpu.md#gs105) Jointure par boucles imbriquées | <code>for o in &amp;orders {</code><br><code>&#160;&#160;&#160;&#160;for c in &amp;customers { if c.id == o.customer_id { emit(o, c); } }</code><br><code>}</code> | <code>let by_id: std::collections::HashMap&lt;_, _&gt; = customers.iter().map(&#124;c&#124; (c.id, c)).collect();</code><br><code>for o in &amp;orders {</code><br><code>&#160;&#160;&#160;&#160;if let Some(c) = by_id.get(&amp;o.customer_id) { emit(o, c); }</code><br><code>}</code> |
| [GS106](../rules/cpu.md#gs106) Tri complet pour extraire un extrême | <code>let mut ordered = scores.clone();</code><br><code>ordered.sort_unstable();</code><br><code>let best = ordered.first().copied();</code> | <code>let best = scores.iter().copied().min();</code> |
| [GS110](../rules/cpu.md#gs110) Objet coûteux instancié dans une boucle<br>crate regex | <code>for code in codes { if Regex::new(expr)?.is_match(code) { emit(code); } }</code> | <code>let pattern = Regex::new(expr)?;</code><br><code>for code in codes { if pattern.is_match(code) { emit(code); } }</code> |
| [GS111](../rules/cpu.md#gs111) Récursion sur sous-problèmes répétés | <code>fn fib(n: u32) -&gt; u64 {</code><br><code>&#160;&#160;&#160;&#160;if n &lt; 2 { n.into() } else { fib(n-1) + fib(n-2) }</code><br><code>}</code> | <code>fn fib(n: u32) -&gt; u64 {</code><br><code>&#160;&#160;&#160;&#160;let (mut a, mut b) = (0, 1);</code><br><code>&#160;&#160;&#160;&#160;for _ in 0..n { (a, b) = (b, a+b); }</code><br><code>&#160;&#160;&#160;&#160;a</code><br><code>}</code> |
| [GS201](../rules/memory.md#gs201) Lecture complète d’un flux volumineux | <code>let data = std::fs::read(path)?;</code><br><code>output.write_all(&amp;data)?;</code> | <code>let mut source = std::fs::File::open(path)?;</code><br><code>std::io::copy(&amp;mut source, &amp;mut output)?;</code> |
| [GS202](../rules/memory.md#gs202) Capacité connue mais collection sous-dimensionnée | <code>let mut out = Vec::new();</code><br><code>for row in rows { out.push(row.name); }</code> | <code>let mut out = Vec::with_capacity(rows.len());</code><br><code>for row in rows { out.push(row.name); }</code> |
| [GS204](../rules/memory.md#gs204) Cache ou abonnements sans borne<br>LruCache du crate lru, initialisé une fois avec capacité positive | <code>cache.insert(id, value);</code> | <code>cache.put(id, value);</code> |
| [GS205](../rules/memory.md#gs205) Rétention de données sans limite<br>crate redis | <code>let _: () = redis::Commands::set(&amp;mut conn, key, payload)?;</code> | <code>let _: () = redis::Commands::set_ex(&amp;mut conn, key, payload, 30 * 86_400)?;</code> |
| [GS301](../rules/io.md#gs301) Relecture d’un fichier invariant | <code>for row in rows { process(row, &amp;std::fs::read_to_string(path)?); }</code> | <code>let settings = std::fs::read_to_string(path)?;</code><br><code>for row in rows { process(row, &amp;settings); }</code> |
| [GS302](../rules/io.md#gs302) E/S unitaires sans tampon | <code>for b in payload { file.write_all(&amp;[b])?; }</code> | <code>let mut out = std::io::BufWriter::new(file);</code><br><code>for b in payload { out.write_all(&amp;[b])?; }</code><br><code>out.flush()?;</code> |
| [GS304](../rules/io.md#gs304) Logs fréquents ou formatés avant filtrage<br>Le macro log::debug! peut déjà court-circuiter selon le niveau configuré | <code>let detail = format_row(row);</code><br><code>log::debug!(&quot;Entrée {}&quot;, detail);</code> | <code>if log::log_enabled!(log::Level::Debug) {</code><br><code>&#160;&#160;&#160;&#160;log::debug!(&quot;Entrée {}&quot;, format_row(row));</code><br><code>}</code> |
| [GS401](../rules/network.md#gs401) Appels HTTP unitaires dans une boucle | <code>for id in &amp;ids { emit(api.get_item(*id).await?); }</code> | <code>let by_id = api.get_items_by_id(&amp;ids).await?;</code><br><code>for id in &amp;ids { emit(&amp;by_id[id]); }</code> |
| [GS403](../rules/network.md#gs403) Appel distant récurrent sans cache<br>moka::future::Cache, capacity et TTL configurés | <code>let label = upstream.get_label(&amp;key).await?;</code> | <code>let label = labels.try_get_with(key.clone(), upstream.get_label(&amp;key)).await?;</code> |
| [GS405](../rules/network.md#gs405) Sondage réseau trop fréquent<br>Tokio, le producteur pousse la valeur quand elle change | <code>loop {</code><br><code>&#160;&#160;&#160;&#160;render(get_status().await?);</code><br><code>&#160;&#160;&#160;&#160;tokio::time::sleep(Duration::from_millis(250)).await;</code><br><code>}</code> | <code>while let Some(status) = updates.recv().await { render(status); }</code> |
| [GS406](../rules/network.md#gs406) Réponse API surdimensionnée<br>SQLx | <code>let entries = sqlx::query_as::&lt;_, Entry&gt;(&quot;SELECT * FROM entries&quot;).fetch_all(pool).await?;</code> | <code>let entries = sqlx::query_as::&lt;_, EntrySummary&gt;(</code><br><code>&#160;&#160;&#160;&#160;&quot;SELECT id, title FROM entries ORDER BY id LIMIT 50&quot;</code><br><code>).fetch_all(pool).await?;</code> |
| [GS408](../rules/network.md#gs408) Télémétrie émise échantillon par échantillon | <code>for sample in &amp;samples { send(std::slice::from_ref(sample)).await?; }</code> | <code>for batch in samples.chunks(32) { send(batch).await?; }</code> |
| [GS501](../rules/db.md#gs501) Requêtes SQL ou relations ORM dans une boucle<br>SQLx, même ensemble de livres | <code>for book in books { emit(author_name(pool, book.author_id).await?); }</code> | <code>let names = sqlx::query_scalar::&lt;_, String&gt;(</code><br><code>&#160;&#160;&#160;&#160;&quot;SELECT a.name FROM books b JOIN authors a ON a.id=b.author_id ORDER BY b.id&quot;</code><br><code>).fetch_all(pool).await?;</code><br><code>for name in names { emit(name); }</code> |
| [GS502](../rules/db.md#gs502) Projection SQL trop large<br>SQLx | <code>let books = sqlx::query_as::&lt;_, Book&gt;(&quot;SELECT * FROM books&quot;).fetch_all(pool).await?;</code> | <code>let books = sqlx::query_as::&lt;_, BookSummary&gt;(&quot;SELECT id, title FROM books&quot;).fetch_all(pool).await?;</code> |
| [GS503](../rules/db.md#gs503) Filtre ou agrégat déplacé vers l’application<br>SQLx | <code>let count = load_books(pool).await?.iter().filter(&#124;book&#124; book.published).count() as i64;</code> | <code>let count = sqlx::query_scalar::&lt;_, i64&gt;(&quot;SELECT COUNT(*) FROM books WHERE published&quot;)</code><br><code>&#160;&#160;&#160;&#160;.fetch_one(pool).await?;</code> |
| [GS504](../rules/db.md#gs504) Insertions unitaires sans lot ni transaction<br>SQLx et PostgreSQL | <code>for name in names {</code><br><code>&#160;&#160;&#160;&#160;sqlx::query(&quot;INSERT INTO labels(name) VALUES ($1)&quot;).bind(name).execute(pool).await?;</code><br><code>}</code> | <code>sqlx::query(&quot;INSERT INTO labels(name) SELECT unnest($1::text[])&quot;)</code><br><code>&#160;&#160;&#160;&#160;.bind(&amp;names).execute(pool).await?;</code> |
| [GS505](../rules/db.md#gs505) Liste de résultats sans limite<br>SQLx et PostgreSQL | <code>let rows = sqlx::query(&quot;SELECT id, title FROM books ORDER BY id&quot;).fetch_all(pool).await?;</code> | <code>let rows = sqlx::query(&quot;SELECT id, title FROM books WHERE id &gt; $1 ORDER BY id LIMIT 50&quot;)</code><br><code>&#160;&#160;&#160;&#160;.bind(after_id).fetch_all(pool).await?;</code> |
| [GS507](../rules/db.md#gs507) Connexion à la base sans réutilisation<br>SQLx, PgPool partagé | <code>let conn = PgConnection::connect(dsn).await?;</code><br><code>return read(conn).await;</code> | <code>let conn = pool.acquire().await?;</code><br><code>return read(conn).await;</code> |
| [GS701](../rules/idle.md#gs701) Attente active sur une condition<br>Condvar, le producteur écrit sous verrou puis notifie | <code>while !ready.load(Ordering::Acquire) { std::hint::spin_loop(); }</code> | <code>let guard = mutex.lock()?;</code><br><code>let _guard = event.wait_while(guard, &#124;ready&#124; !*ready)?;</code> |
| [GS802](../rules/infra.md#gs802) Configuration de développement active en production<br>Profil Rust release, vérifier la politique de dépassement des entiers | <code>cargo run</code> | <code>cargo build --release</code><br><code>./target/release/museum</code> |
