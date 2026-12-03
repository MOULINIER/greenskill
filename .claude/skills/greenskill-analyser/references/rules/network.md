# Règles GreenSkill · network

<!-- Généré par tools/build_kb.py depuis kb/rules/. -->

## GS401

**Appels HTTP unitaires dans une boucle**

network · major · heuristic · n requêtes → ⌈n / taille de lot⌉

**Pourquoi** - Chaque requête a des en-têtes, un passage par le serveur et un aller-retour. Pour 100 objets à 20 ms de latence séquentielle, le plancher passe d’environ 2 s à 20 ms avec un seul lot.

**Correction** - Dédupliquer les clés, appeler un endpoint batch par lots bornés, puis réassocier les résultats aux clés en conservant ordre et erreurs individuelles.

**Quand conserver le code** - Un endpoint peut interdire le batch ou imposer une réponse avant la requête suivante. Éviter les lots qui dépassent les limites serveur ou aggravent des retries partiels.

**Références** - 115 BP (RWEB) `RWEB_0021` `RWEB_0047`

**Cas de référence**

- [c/GS401-exhibit-endpoints](../../../../../dataset/cases/c/GS401-exhibit-endpoints)
- [cpp/GS401-texture-metadata](../../../../../dataset/cases/cpp/GS401-texture-metadata)
- [csharp/GS401-batch-surf-spots](../../../../../dataset/cases/csharp/GS401-batch-surf-spots)
- [javascript/GS401-exhibit-batch](../../../../../dataset/cases/javascript/GS401-exhibit-batch)
- [php/GS401-swell-forecast-batch](../../../../../dataset/cases/php/GS401-swell-forecast-batch)
- [python/GS401-http-batch](../../../../../dataset/cases/python/GS401-http-batch)

**csharp**

Avant

```csharp
var rows = new List<Item>();
foreach (var id in ids) rows.Add(await api.GetItemAsync(id, ct));
```

Après

```csharp
var byId = await api.GetItemsByIdAsync(ids, ct);
var rows = ids.Select(id => byId[id]).ToList();
```

**go**

Avant

```go
for _, id := range ids {
    row, err := api.GetItem(ctx, id)
    if err != nil { return err }
    emit(row)
}
```

Après

```go
byID, err := api.GetItemsByID(ctx, ids)
if err != nil { return err }
for _, id := range ids { emit(byID[id]) }
```

**java**

Avant

```java
var rows = new ArrayList<Item>();
for (long id : ids) rows.add(api.getItem(id));
```

Après

```java
var byId = api.getItemsById(ids);
var rows = ids.stream().map(byId::get).toList();
```

**javascript**

Avant

```javascript
const rows = [];
for (const id of ids) rows.push(await api.getItem(id));
```

Après

```javascript
const byId = new Map((await api.getItems(ids)).map(row => [row.id, row]));
const rows = ids.map(id => byId.get(id));
```

**php**

Avant

```php
$rows = [];
foreach ($ids as $id) $rows[] = $api->getItem($id);
```

Après

```php
$byId = $api->getItemsById($ids);
$rows = array_map(fn ($id) => $byId[$id], $ids);
```

**python**

Avant

```python
rows = [get_item(key) for key in ids]
```

Après

```python
by_id = {row['id']: row for row in get_items(ids)}
rows = [by_id[key] for key in ids]
```

**rust**

Avant

```rust
for id in &ids { emit(api.get_item(*id).await?); }
```

Après

```rust
let by_id = api.get_items_by_id(&ids).await?;
for id in &ids { emit(&by_id[id]); }
```

**typescript**

Avant

```typescript
const rows: Item[] = [];
for (const id of ids) rows.push(await api.getItem(id));
```

Après

```typescript
const byId = new Map<string, Item>((await api.getItems(ids)).map(row => [row.id, row]));
const rows = ids.map(id => byId.get(id));
```

## GS402

**Attentes séquentielles indépendantes**

network · major · heuristic · Latence idéale n·L → ⌈n/k⌉·L à concurrence k

**Pourquoi** - Chaque `await` empêche le départ du suivant. La concurrence réduit le temps d’attente total, mais le nombre d’appels et les octets peuvent rester identiques.

**Correction** - Préférer un batch si disponible. Sinon borner les tâches simultanées, agréger les résultats dans l’ordre requis et gérer annulation, erreurs, délais et limites serveur.

**Quand conserver le code** - Garder le séquentiel quand les opérations se dépendent ou modifient un état partagé. EF Core interdit les opérations parallèles sur le même DbContext.

**Références** - Linters `ESLint:no-await-in-loop`

**Cas de référence**

- [javascript/GS402-swell-concurrency](../../../../../dataset/cases/javascript/GS402-swell-concurrency)

**csharp**

Avant

```csharp
var rows = new List<Item>();
foreach (var id in ids) rows.Add(await LoadAsync(id, ct));
```

Après

```csharp
var rows = new List<Item>();
foreach (var chunk in ids.Chunk(8))
    rows.AddRange(await Task.WhenAll(chunk.Select(id => LoadAsync(id, ct))));
```

**javascript**

Avant

```javascript
const rows = [];
for (const id of ids) rows.push(await load(id));
```

Après

```javascript
const rows = [];
for (let i = 0; i < ids.length; i += 8) {
  rows.push(...await Promise.all(ids.slice(i, i + 8).map(id => load(id))));
}
```

**python**

Avant

```python
rows = [await load(item_id) for item_id in ids]
```

Après

```python
from itertools import batched
rows = []
for chunk in batched(ids, 8):
    rows.extend(await asyncio.gather(*(load(x) for x in chunk)))
```

**typescript**

Avant

```typescript
const rows: Item[] = [];
for (const id of ids) rows.push(await load(id));
```

Après

```typescript
const rows: Item[] = [];
for (let i = 0; i < ids.length; i += 8) {
  const chunk = ids.slice(i, i + 8);
  rows.push(...await Promise.all(chunk.map(id => load(id))));
}
```

## GS403

**Appel distant récurrent sans cache**

network · major · llm · Appels amont ≈ requêtes × (1 − taux de hit)

**Pourquoi** - Lire toujours la même version répète transferts, décodage et travail serveur. À 95 % de hits, le nombre d’appels amont tombe à environ un vingtième.

**Correction** - Mettre en cache par ressource, version, paramètres et périmètre d’accès. Borner taille et TTL, coalescer les miss concurrents et invalider sur écriture.

**Quand conserver le code** - Une réponse temps réel ou privée peut exiger une lecture amont à chaque fois. Un ETag valide la fraîcheur avec un aller-retour et supprime seulement le corps si inchangé.

**Références** - RGESN 2024 `7.1` · 115 BP (RWEB) `RWEB_0016` `RWEB_0025` `RWEB_0072`

**Cas de référence**

- [javascript/GS403-alert-profile-ttl](../../../../../dataset/cases/javascript/GS403-alert-profile-ttl)
- [php/GS403-beach-weather-ttl](../../../../../dataset/cases/php/GS403-beach-weather-ttl)

**csharp · IMemoryCache dédié avec SizeLimit**

Avant

```csharp
return await upstream.GetLabelAsync(key, ct);
```

Après

```csharp
return await cache.GetOrCreateAsync(key, async entry => {
    entry.SetSize(1).SetAbsoluteExpiration(TimeSpan.FromSeconds(30));
    return await upstream.GetLabelAsync(key, ct);
});
```

**go · Cache borné de l’application**

Avant

```go
label, err := upstream.GetLabel(ctx, id)
```

Après

```go
label, err := cachedLabels.GetOrLoad(ctx, id, 30*time.Second, upstream.GetLabel)
```

**java · Caffeine**

Avant

```java
String label(String key) { return upstream.getLabel(key); }
```

Après

```java
Cache<String, String> labels = Caffeine.newBuilder().maximumSize(512)
    .expireAfterWrite(Duration.ofSeconds(30)).build();
String label(String key) { return labels.get(key, upstream::getLabel); }
```

**javascript · lru-cache, catalogue public**

Avant

```javascript
const label = key => upstream.getLabel(key);
```

Après

```javascript
const cache = new LRUCache({ max: 512, ttl: 30_000 });
async function label(key) {
  const cached = cache.get(key);
  if (cached !== undefined) return cached;
  const value = await upstream.getLabel(key);
  cache.set(key, value);
  return value;
}
```

**php · Laravel**

Avant

```php
$label = $upstream->getLabel($id);
```

Après

```php
$label = Cache::remember('public-label:' . $id, 30, fn () => $upstream->getLabel($id));
```

**python**

Avant

```python
def label(key): return upstream.get_label(key)
```

Après

```python
@cachetools.func.ttl_cache(maxsize=512, ttl=30)
def label(key): return upstream.get_label(key)
```

**rust · moka::future::Cache, capacity et TTL configurés**

Avant

```rust
let label = upstream.get_label(&key).await?;
```

Après

```rust
let label = labels.try_get_with(key.clone(), upstream.get_label(&key)).await?;
```

**typescript · lru-cache, catalogue public**

Avant

```typescript
const label = (key: string) => upstream.getLabel(key);
```

Après

```typescript
const labels = new LRUCache<string, string>({ max: 512, ttl: 30_000 });
async function label(key: string) {
  const cached = labels.get(key);
  if (cached !== undefined) return cached;
  const value = await upstream.getLabel(key);
  labels.set(key, value);
  return value;
}
```

## GS404

**Client HTTP ou pool recréé par appel**

network · major · heuristic · Jusqu’à n handshakes → quelques connexions réutilisées

**Pourquoi** - Un nouveau pool peut rouvrir TCP, TLS et refaire la résolution DNS. À fort débit, sockets en TIME_WAIT et files de connexion augmentent la latence et la mémoire.

**Correction** - Partager un client ou un transport long-vivant, lire ou fermer correctement les réponses et borner les délais. En .NET, utiliser IHttpClientFactory ou PooledConnectionLifetime.

**Quand conserver le code** - Un transport isolé peut être nécessaire pour des certificats ou des proxies différents. Un http.Client Go neuf avec le transport par défaut partage déjà ses connexions.

**Cas de référence**

- [csharp/GS404-reuse-http-client](../../../../../dataset/cases/csharp/GS404-reuse-http-client)
- [go/GS404-swell-http-client](../../../../../dataset/cases/go/GS404-swell-http-client)
- [python/GS404-http-keepalive](../../../../../dataset/cases/python/GS404-http-keepalive)

**csharp · IHttpClientFactory, réutilisation des handlers**

Avant

```csharp
using var client = new HttpClient();
return await client.GetStringAsync(uri, ct);
```

Après

```csharp
using var client = clientFactory.CreateClient("catalog");
return await client.GetStringAsync(uri, ct);
```

**go · sharedClient créé au démarrage, corps lu ou fermé**

Avant

```go
client := &http.Client{Transport: &http.Transport{}, Timeout: 5 * time.Second}
return fetchAndCloseBody(client, url)
```

Après

```go
return fetchAndCloseBody(sharedClient, url)
```

**java · Java 21**

Avant

```java
for (var request : requests) {
    emit(HttpClient.newHttpClient().send(request, HttpResponse.BodyHandlers.ofString()));
}
```

Après

```java
try (var client = HttpClient.newHttpClient()) {
    for (var request : requests) emit(client.send(request, HttpResponse.BodyHandlers.ofString()));
}
```

**javascript · Undici, fetch et Agent du même module**

Avant

```javascript
for (const url of urls) {
  const dispatcher = new Agent();
  try { consume(await (await fetch(url, { dispatcher })).text()); }
  finally { await dispatcher.close(); }
}
```

Après

```javascript
const dispatcher = new Agent();
try {
  for (const url of urls) consume(await (await fetch(url, { dispatcher })).text());
} finally { await dispatcher.close(); }
```

**python · Session par durée de vie ou worker, politique d’erreurs à conserver**

Avant

```python
def get_item(url):
    return requests.get(url, timeout=5).json()
```

Après

```python
with requests.Session() as session:
    for url in urls:
        response = session.get(url, timeout=5)
        response.raise_for_status()
        emit(response.json())
```

## GS405

**Sondage réseau trop fréquent**

network · major · heuristic · Requêtes périodiques ≈ clients × durée / intervalle

**Pourquoi** - À 1 Hz, un client actif émet 3 600 requêtes par heure même sans changement. Chaque réveil peut activer le CPU du serveur et rallumer ou maintenir la radio mobile.

**Correction** - Employer SSE, webhook ou WebSocket si la source publie ses changements. Sinon suspendre hors usage, espacer avec jitter, utiliser ETag et éviter les requêtes simultanées.

**Quand conserver le code** - Une connexion maintenue est coûteuse ou impossible derrière certains proxies ou appareils. Si les mises à jour sont rares et tolèrent un délai, le polling espacé peut être préférable.

**Références** - creedengo `GCI536` · 115 BP (RWEB) `RWEB_0047`

**Cas de référence**

- [c/GS405-survey-status](../../../../../dataset/cases/c/GS405-survey-status)
- [cpp/GS405-render-farm-status](../../../../../dataset/cases/cpp/GS405-render-farm-status)
- [javascript/GS405-live-swell-feed](../../../../../dataset/cases/javascript/GS405-live-swell-feed)

**csharp**

Avant

```csharp
while (!ct.IsCancellationRequested) {
    Render(await GetStatusAsync(ct));
    await Task.Delay(250, ct);
}
```

Après

```csharp
await foreach (var status in ReadStatusEventsAsync(ct)) Render(status);
```

**go**

Avant

```go
for ctx.Err() == nil {
    render(getStatus(ctx))
    time.Sleep(250 * time.Millisecond)
}
```

Après

```go
for status := range subscribeStatus(ctx) { render(status) }
```

**java**

Avant

```java
while (!Thread.currentThread().isInterrupted()) {
    render(getStatus());
    Thread.sleep(250);
}
```

Après

```java
try (var updates = openStatusStream()) { updates.forEachOrdered(App::render); }
```

**javascript**

Avant

```javascript
const timer = setInterval(refresh, 250);
```

Après

```javascript
const updates = new EventSource('/status/events');
updates.onmessage = event => render(JSON.parse(event.data));
return () => updates.close();
```

**php**

Avant

```php
while (!$stop()) { render(getStatus()); usleep(250_000); }
```

Après

```php
foreach (statusEvents() as $status) render($status);
```

**python · Source SSE ou pub/sub, prévoir reprise après interruption**

Avant

```python
while True:
    render(get_status())
    time.sleep(0.25)
```

Après

```python
with open_status_events() as events:
    for status in events:
        render(status)
```

**rust · Tokio, le producteur pousse la valeur quand elle change**

Avant

```rust
loop {
    render(get_status().await?);
    tokio::time::sleep(Duration::from_millis(250)).await;
}
```

Après

```rust
while let Some(status) = updates.recv().await { render(status); }
```

**typescript**

Avant

```typescript
const timer = setInterval(refresh, 250);
```

Après

```typescript
const updates = new EventSource('/status/events');
updates.onmessage = (event: MessageEvent<string>) => render(JSON.parse(event.data));
return () => updates.close();
```

## GS406

**Réponse API surdimensionnée**

network · major · llm · Transfert O(total × champs) → O(page × projection)

**Pourquoi** - Matérialiser puis envoyer 10 000 objets de 2 Kio coûte environ 20 Mo avant compression. Une page de 50 objets avec 300 octets utiles coûte environ 15 Ko.

**Correction** - Définir un DTO ou une projection, une limite maximale et une pagination stable. Mesurer les octets transférés sur le fil et garder un export distinct si le volume complet est utile.

**Quand conserver le code** - Les clients qui doivent travailler hors ligne peuvent demander un snapshot compressé et versionné. Faire évoluer les contrats des clients avant de retirer des champs.

**Références** - creedengo `GCI13` · RGESN 2024 `6.1` · 115 BP (RWEB) `RWEB_0017`

**csharp · EF Core**

Avant

```csharp
return await db.Entries.ToListAsync(ct);
```

Après

```csharp
return await db.Entries.OrderBy(e => e.Id).Take(50)
    .Select(e => new EntrySummary(e.Id, e.Title)).ToListAsync(ct);
```

**go · Adapter Scan à la projection**

Avant

```go
rows, err := db.QueryContext(ctx, `SELECT * FROM entries`)
```

Après

```go
rows, err := db.QueryContext(ctx, `SELECT id, title FROM entries ORDER BY id LIMIT 50`)
```

**java · Spring Data, repository renvoyant une projection `EntrySummary`**

Avant

```java
return repository.findAll();
```

Après

```java
return repository.findByOrderByIdAsc(PageRequest.of(0, 50));
```

**javascript · Prisma**

Avant

```javascript
res.json(await prisma.entry.findMany());
```

Après

```javascript
res.json(await prisma.entry.findMany({
  take: 50, orderBy: { id: 'asc' }, select: { id: true, title: true }
}));
```

**php · Laravel**

Avant

```php
return Entry::all();
```

Après

```php
return Entry::select(['id', 'title'])->orderBy('id')->cursorPaginate(50);
```

**python · Django, première page**

Avant

```python
return JsonResponse(list(Entry.objects.values()), safe=False)
```

Après

```python
page = Entry.objects.order_by('id').values('id', 'title')[:50]
return JsonResponse(list(page), safe=False)
```

**rust · SQLx**

Avant

```rust
let entries = sqlx::query_as::<_, Entry>("SELECT * FROM entries").fetch_all(pool).await?;
```

Après

```rust
let entries = sqlx::query_as::<_, EntrySummary>(
    "SELECT id, title FROM entries ORDER BY id LIMIT 50"
).fetch_all(pool).await?;
```

**typescript · Prisma**

Avant

```typescript
const entries = await prisma.entry.findMany();
```

Après

```typescript
const entries = await prisma.entry.findMany({
  take: 50, orderBy: { id: 'asc' }, select: { id: true, title: true }
});
```

## GS407

**Compression HTTP et cache client absents**

network · major · heuristic · Octets texte souvent réduits de 60-80 % selon le corpus

**Pourquoi** - Les réponses textuelles répètent des motifs compressibles. Sans cache, chaque visite retransfère le corps et réveille le serveur. Un cache frais sert localement et un 304 évite le corps mais garde l’aller-retour.

**Correction** - Négocier gzip ou Brotli, ajouter `Vary: Accept-Encoding` et mesurer le coût CPU. Donner un cache long aux assets à nom versionné et des validateurs ou un TTL adapté aux GET stables.

**Quand conserver le code** - JPEG, vidéos et petits corps peuvent coûter plus à recomprimer. Les réponses privées exigent une politique adaptée et la compression avec des secrets et du texte contrôlé mérite une protection spécifique.

**Références** - RGESN 2024 `6.2` `6.3` · 115 BP (RWEB) `RWEB_0074` `RWEB_0075` `RWEB_0076` · Linters `Lighthouse:uses-text-compression`

**csharp · ASP.NET Core, assets publics avec Cache-Control configuré au proxy**

Avant

```csharp
app.UseStaticFiles();
```

Après

```csharp
builder.Services.AddResponseCompression(o => o.EnableForHttps = true);
var app = builder.Build();
app.UseResponseCompression();
app.UseStaticFiles();
```

**java · Spring Boot, assets statiques versionnés**

Avant

```java
server.compression.enabled=false
spring.web.resources.cache.cachecontrol.no-store=true
```

Après

```java
server.compression.enabled=true
spring.web.resources.cache.cachecontrol.max-age=365d
spring.web.resources.cache.cachecontrol.cache-public=true
```

**javascript · Express, assets nommés par hash**

Avant

```javascript
app.use('/assets', express.static('dist/assets'));
```

Après

```javascript
app.use(compression());
app.use('/assets', express.static('dist/assets', {
  immutable: true, maxAge: '1y'
}));
```

**php · GET public stable, compression négociée par le serveur HTTP**

Avant

```php
header('Cache-Control: no-store');
echo json_encode($publicCatalog, JSON_THROW_ON_ERROR);
```

Après

```php
header('Cache-Control: public, max-age=60');
echo json_encode($publicCatalog, JSON_THROW_ON_ERROR);
```

**python · Flask, assets versionnés et compression négociée par le proxy**

Avant

```python
return send_from_directory('dist', name)
```

Après

```python
return send_from_directory('dist', name, max_age=31536000, conditional=True)
```

**typescript · Express, assets nommés par hash**

Avant

```typescript
app.use('/assets', express.static(assetsDir));
```

Après

```typescript
const options = { immutable: true, maxAge: '1y' };
app.use(compression());
app.use('/assets', express.static(assetsDir, options));
```

## GS408

**Télémétrie émise échantillon par échantillon**

network · major · llm · n transmissions → ⌈n / taille de lot⌉

**Pourquoi** - Un petit échantillon peut peser moins que ses en-têtes. Sur mobile, les envois rapprochés multiplient les réveils radio et peuvent empêcher le retour en veille.

**Correction** - Tamponner par taille et délai, transmettre sur changement si toléré et inclure timestamp, séquence et reprise idempotente. Borner le buffer et vider selon la politique de perte.

**Quand conserver le code** - Les alertes urgentes ou les données temps réel peuvent exiger un envoi immédiat. Préserver la résolution des signaux utiles et les bornes de latence.

**Références** - RGESN 2024 `6.6` · 115 BP (RWEB) `RWEB_0021`

**csharp**

Avant

```csharp
foreach (var sample in samples) await SendAsync(new[] { sample }, ct);
```

Après

```csharp
foreach (var batch in samples.Chunk(32)) await SendAsync(batch, ct);
```

**go**

Avant

```go
for _, sample := range samples {
    if err := send(ctx, []Sample{sample}); err != nil { return err }
}
```

Après

```go
for batch := range slices.Chunk(samples, 32) {
    if err := send(ctx, batch); err != nil { return err }
}
```

**java · Liste à accès indexé, envoi synchrone**

Avant

```java
for (Sample sample : samples) send(List.of(sample));
```

Après

```java
for (int i = 0; i < samples.size(); i += 32)
    send(samples.subList(i, Math.min(i + 32, samples.size())));
```

**javascript**

Avant

```javascript
for (const sample of samples) await send([sample]);
```

Après

```javascript
for (let i = 0; i < samples.length; i += 32) await send(samples.slice(i, i + 32));
```

**php · Tableau déjà borné**

Avant

```php
foreach ($samples as $sample) send([$sample]);
```

Après

```php
foreach (array_chunk($samples, 32) as $batch) send($batch);
```

**python**

Avant

```python
for sample in samples: send([sample])
```

Après

```python
from itertools import batched
for chunk in batched(samples, 32): send(chunk)
```

**rust · Reqwest avec sérialisation JSON, le serveur accepte des lots**

Avant

```rust
async fn upload(client: &reqwest::Client, samples: &[u64]) -> reqwest::Result<()> {
    for sample in samples {
        client.post("https://example.test/measurements").json(&[sample]).send().await?;
    }
    Ok(())
}
```

Après

```rust
async fn upload(client: &reqwest::Client, samples: &[u64]) -> reqwest::Result<()> {
    for batch in samples.chunks(32) {
        client.post("https://example.test/measurements").json(batch).send().await?;
    }
    Ok(())
}
```

**typescript**

Avant

```typescript
async function upload(samples: Sample[]) {
  for (const sample of samples) await send([sample]);
}
```

Après

```typescript
async function upload(samples: Sample[]) {
  for (let i = 0; i < samples.length; i += 32) await send(samples.slice(i, i + 32));
}
```
