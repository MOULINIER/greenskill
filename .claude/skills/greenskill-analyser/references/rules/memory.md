# Règles GreenSkill · memory

<!-- Généré par tools/build_kb.py depuis kb/rules/. -->

## GS201

**Lecture complète d’un flux volumineux**

memory · major · static · Mémoire O(fichier) → O(tampon + ligne)

**Pourquoi** - Lire puis découper conserve un buffer complet et souvent une copie par ligne. Un fichier de 500 Mo peut donc dépasser le gigaoctet avec le décodage et les objets.

**Correction** - Lire par itérateur, lignes ou blocs bornés et traiter au fil de l’eau. Borner la taille d’un enregistrement et fermer le flux même en cas d’erreur.

**Quand conserver le code** - Un petit fichier borné ou un parseur qui exige l’accès aléatoire peut justifier une lecture intégrale. Conserver le décodage et le traitement des fins de ligne.

**Références** - Linters `Ruff:FURB129`

**Cas de référence**

- [c/GS201-sample-records](../../../../../dataset/cases/c/GS201-sample-records)
- [cpp/GS201-scene-records](../../../../../dataset/cases/cpp/GS201-scene-records)
- [javascript/GS201-telemetry-file-stream](../../../../../dataset/cases/javascript/GS201-telemetry-file-stream)
- [python/GS201-file-stream](../../../../../dataset/cases/python/GS201-file-stream)

**csharp**

Avant

```csharp
foreach (string line in File.ReadAllLines(path)) Process(line);
```

Après

```csharp
foreach (string line in File.ReadLines(path)) Process(line);
```

**go**

Avant

```go
data, err := io.ReadAll(source)
if err != nil { return err }
_, err = io.Copy(dest, bytes.NewReader(data))
return err
```

Après

```go
_, err := io.Copy(dest, source)
return err
```

**java**

Avant

```java
for (String line : Files.readAllLines(path)) process(line);
```

Après

```java
try (var lines = Files.lines(path)) { lines.forEachOrdered(App::process); }
```

**javascript · Node.js, lignes non vides**

Avant

```javascript
for (const line of (await readFile(path, 'utf8')).split(/\r?\n/).filter(Boolean)) consume(line);
```

Après

```javascript
const lines = createInterface({ input: createReadStream(path), crlfDelay: Infinity });
for await (const line of lines) if (line) consume(line);
```

**php**

Avant

```php
foreach (file($path) as $line) process($line);
```

Après

```php
$file = fopen($path, 'r');
if ($file === false) throw new RuntimeException('Fichier illisible');
try {
    while (($line = fgets($file)) !== false) process($line);
} finally {
    fclose($file);
}
```

**python**

Avant

```python
with open(path, encoding='utf-8') as file:
    for line in file.readlines(): process(line)
```

Après

```python
with open(path, encoding='utf-8') as file:
    for line in file: process(line)
```

**rust**

Avant

```rust
let data = std::fs::read(path)?;
output.write_all(&data)?;
```

Après

```rust
let mut source = std::fs::File::open(path)?;
std::io::copy(&mut source, &mut output)?;
```

**typescript · Node.js, lignes non vides**

Avant

```typescript
const lines: string[] = (await readFile(path, 'utf8')).split(/\r?\n/);
for (const line of lines) if (line) consume(line);
```

Après

```typescript
const source = createInterface({ input: createReadStream(path), crlfDelay: Infinity });
for await (const line of source) if (line) consume(line);
```

## GS202

**Capacité connue mais collection sous-dimensionnée**

memory · major · heuristic · O(log n) réallocations → 0 avec capacité exacte

**Pourquoi** - Une collection à croissance géométrique réalloue de plus en plus gros et recopie O(n) éléments au total. Lors de la croissance, l’ancien et le nouveau buffer peuvent coexister.

**Correction** - Réserver la taille connue avec `ArrayList(n)`, `List<T>(n)`, `make(..., 0, n)` ou `Vec::with_capacity(n)`. Utiliser une borne raisonnable quand peu d’éléments passent le filtre.

**Quand conserver le code** - Ne pas réserver une estimation non bornée fournie par l’utilisateur. Si le résultat est presque toujours vide ou petit, l’allocation immédiate peut coûter plus cher.

**Références** - creedengo `GCI32` · Linters `PMD:InsufficientStringBufferDeclaration` `golangci-lint:prealloc`

**Cas de référence**

- [cpp/GS202-render-vertices](../../../../../dataset/cases/cpp/GS202-render-vertices)
- [csharp/GS202-receivable-list-capacity](../../../../../dataset/cases/csharp/GS202-receivable-list-capacity)
- [go/GS202-swell-export-capacity](../../../../../dataset/cases/go/GS202-swell-export-capacity)
- [rust/GS202-depth-samples](../../../../../dataset/cases/rust/GS202-depth-samples)

**csharp**

Avant

```csharp
var outRows = new List<Row>();
foreach (var entry in entries) outRows.Add(Map(entry));
```

Après

```csharp
var outRows = new List<Row>(entries.Count);
foreach (var entry in entries) outRows.Add(Map(entry));
```

**go · Si nil et vide sont équivalents, par exemple hors sérialisation JSON**

Avant

```go
var out []string
for _, row := range rows { out = append(out, row.Name) }
```

Après

```go
out := make([]string, 0, len(rows))
for _, row := range rows { out = append(out, row.Name) }
```

**java**

Avant

```java
var out = new ArrayList<String>();
for (Order order : orders) out.add(order.label());
```

Après

```java
var out = new ArrayList<String>(orders.size());
for (Order order : orders) out.add(order.label());
```

**rust**

Avant

```rust
let mut out = Vec::new();
for row in rows { out.push(row.name); }
```

Après

```rust
let mut out = Vec::with_capacity(rows.len());
for row in rows { out.push(row.name); }
```

## GS203

**Matérialisation d’un intermédiaire inutile**

memory · major · static · Mémoire auxiliaire O(n) → O(1)

**Pourquoi** - Construire une liste intermédiaire réserve n emplacements, peut retenir n valeurs et impose un second parcours. Un consommateur qui court-circuite peut souvent s’arrêter bien avant.

**Correction** - Chaîner un itérateur ou fusionner production et consommation. Utiliser `any`/`some` pour une question d’existence avec un prédicat pur.

**Quand conserver le code** - Matérialiser si plusieurs passes, une frontière d’E/S, le tri ou un instantané l’exigent. Un itérateur garde parfois une ressource ouverte plus longtemps.

**Références** - creedengo `GCI404` · Linters `Ruff:C419` `Ruff:PERF101` `unicorn/prefer-array-find`

**Cas de référence**

- [csharp/GS203-materialized-surf-rollup](../../../../../dataset/cases/csharp/GS203-materialized-surf-rollup)
- [python/GS203-materialized-sum](../../../../../dataset/cases/python/GS203-materialized-sum)

**csharp**

Avant

```csharp
foreach (var row in rows.Where(IsActive).ToList()) Emit(row);
```

Après

```csharp
foreach (var row in rows.Where(IsActive)) Emit(row);
```

**java**

Avant

```java
var active = rows.stream().filter(Row::active).toList();
active.forEach(App::emit);
```

Après

```java
rows.stream().filter(Row::active).forEachOrdered(App::emit);
```

**javascript**

Avant

```javascript
const first = items.filter(isActive)[0];
```

Après

```javascript
const first = items.find(isActive);
```

**python**

Avant

```python
exists = any([is_active(item) for item in items])
```

Après

```python
exists = any(is_active(item) for item in items)
```

**typescript**

Avant

```typescript
const first = (items: Item[]) => items.filter(isActive)[0];
```

Après

```typescript
const first = (items: Item[]): Item | undefined => items.find(isActive);
```

## GS204

**Cache ou abonnements sans borne**

memory · major · heuristic · Mémoire O(clés ou montages cumulés) → O(borne)

**Pourquoi** - Les références fortes empêchent le GC de libérer les entrées. Après un million de clés de 1 Kio, la charge utile seule approche 1 Gio. Les abonnements orphelins répètent aussi leurs callbacks.

**Correction** - Borner par nombre ou poids avec éviction et TTL selon fraîcheur. Désabonner à la fin du cycle de vie, annuler les tâches et mesurer le taux de succès du cache.

**Quand conserver le code** - Un index immuable sur un domaine prouvé petit et fini peut vivre aussi longtemps que le processus. Un TTL seul ne borne pas les rafales.

**Références** - creedengo `GCI89`

**csharp · Microsoft.Extensions.Caching.Memory, cache dédié**

Avant

```csharp
var cache = new MemoryCache(new MemoryCacheOptions());
cache.Set(key, value);
```

Après

```csharp
var cache = new MemoryCache(new MemoryCacheOptions { SizeLimit = 1024 });
cache.Set(key, value, new MemoryCacheEntryOptions().SetSize(1));
```

**go · Tampon local à un seul producteur, valeurs recalculables**

Avant

```go
cache[id] = value
```

Après

```go
if len(cache) >= 1024 { clear(cache) }
cache[id] = value
```

**java · Caffeine**

Avant

```java
var cache = new ConcurrentHashMap<Long, Label>();
```

Après

```java
Cache<Long, Label> cache = Caffeine.newBuilder().maximumSize(1_024).build();
```

**javascript**

Avant

```javascript
window.addEventListener('resize', update);
```

Après

```javascript
window.addEventListener('resize', update);
return () => window.removeEventListener('resize', update);
```

**php · ReactPHP**

Avant

```php
$eventLoop->addReadStream($stream, $onRead);
```

Après

```php
$eventLoop->addReadStream($stream, $onRead);
return fn() => $eventLoop->removeReadStream($stream);
```

**python**

Avant

```python
@functools.cache
def display_name(key): return fetch_name(key)
```

Après

```python
@functools.lru_cache(maxsize=1024)
def display_name(key): return fetch_name(key)
```

**rust · LruCache du crate lru, initialisé une fois avec capacité positive**

Avant

```rust
cache.insert(id, value);
```

Après

```rust
cache.put(id, value);
```

**typescript**

Avant

```typescript
function mount(update: () => void) {
  window.addEventListener('resize', update);
}
```

Après

```typescript
function mount(update: () => void): () => void {
  window.addEventListener('resize', update);
  return () => window.removeEventListener('resize', update);
}
```

## GS205

**Rétention de données sans limite**

memory · major · llm · Stockage brut ≈ débit × durée

**Pourquoi** - À un échantillon de 1 Kio par seconde, une source produit environ 86 Mo/jour avant index et réplication. Les scans, sauvegardes et copies croissent avec l’historique.

**Correction** - Définir une durée par classe de données et automatiser purge ou archivage. Agréger avant purge si l’historique est utile, puis appliquer le cycle de vie aux sauvegardes et réplicas.

**Quand conserver le code** - Les obligations de conservation, les incidents en cours et les données de référence peuvent imposer une durée supérieure. Les agrégats doivent préserver les statistiques requises.

**Références** - RGESN 2024 `7.2` · 115 BP (RWEB) `RWEB_0023` `RWEB_0079`

**csharp · StackExchange.Redis**

Avant

```csharp
await redis.StringSetAsync(key, json);
```

Après

```csharp
await redis.StringSetAsync(key, json, TimeSpan.FromDays(30));
```

**go · go-redis**

Avant

```go
return redisClient.Set(ctx, key, payload, 0).Err()
```

Après

```go
return redisClient.Set(ctx, key, payload, 30*24*time.Hour).Err()
```

**java · Jedis**

Avant

```java
redis.set(key, json);
```

Après

```java
redis.setex(key, 30L * 24 * 3600, json);
```

**javascript · node-redis**

Avant

```javascript
await redis.set(key, JSON.stringify(event));
```

Après

```javascript
await redis.set(key, JSON.stringify(event), { EX: 30 * 86400 });
```

**php · PhpRedis**

Avant

```php
$redis->set($key, $json);
```

Après

```php
$redis->setEx($key, 30 * 86400, $json);
```

**python · PyMongo, captured_at doit être une date BSON**

Avant

```python
def ingest(rows): raw.insert_many(rows)
```

Après

```python
raw.create_index('captured_at', expireAfterSeconds=30 * 86_400)
def ingest(rows): raw.insert_many(rows)
```

**rust · crate redis**

Avant

```rust
let _: () = redis::Commands::set(&mut conn, key, payload)?;
```

Après

```rust
let _: () = redis::Commands::set_ex(&mut conn, key, payload, 30 * 86_400)?;
```

**sql · PostgreSQL, index ou partitions par ts à gros volume**

Avant

```sql
CREATE TABLE samples (ts timestamptz NOT NULL, reading double precision);
```

Après

```sql
-- Tâche quotidienne, après rollup et contrôle de la rétention
DELETE FROM samples WHERE ts < now() - INTERVAL '30 days';
```

**typescript · node-redis**

Avant

```typescript
const store = (key: string, event: Sample) => redis.set(key, JSON.stringify(event));
```

Après

```typescript
const store = (key: string, event: Sample) =>
  redis.set(key, JSON.stringify(event), { EX: 30 * 86400 });
```

## GS206

**Tampon agrandi par pas constant dans une boucle**

memory · major · heuristic · O(n) redimensionnements et jusqu'à O(n²) octets copiés → O(log n) redimensionnements et O(n) octets copiés

**Pourquoi** - Demander régulièrement quelques éléments supplémentaires multiplie les appels à l'allocateur. Si le bloc ne peut pas grandir sur place, realloc doit le déplacer et recopier son contenu.

**Correction** - Allouer la taille finale si elle est connue. Sinon maintenir taille et capacité séparément, agrandir géométriquement à saturation, vérifier les débordements et tester le pointeur temporaire avant de remplacer le tampon.

**Quand conserver le code** - Une limite stricte de mémoire peut exclure la capacité excédentaire. Selon l'allocateur et la disposition du tas, une croissance sur place peut éviter les copies. Mesurer la mémoire et le temps en release.

**Références** - Autres <https://www.gnu.org/software/libc/manual/html_node/Changing-Block-Size.html>

**Cas de référence**

- [c/GS206-sample-buffer](../../../../../dataset/cases/c/GS206-sample-buffer)

**c · capacité initiale positive, entrées bornées pour exclure les débordements**

Avant

```c
for (size_t n = 0; next(&entry); ++n) {
    int *p = realloc(entries, (n + 1) * sizeof *entries);
    if (!p) { free(entries); return 0; }
    entries = p;
    entries[n] = entry;
}
```

Après

```c
for (size_t n = 0; next(&entry); ++n) {
    if (n == capacity) {
        size_t next_capacity = 2 * capacity;
        int *p = realloc(entries, next_capacity * sizeof *entries);
        if (!p) { free(entries); return 0; }
        entries = p;
        capacity = next_capacity;
    }
    entries[n] = entry;
}
```
