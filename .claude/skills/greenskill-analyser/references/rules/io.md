# Règles GreenSkill · io

<!-- Généré par tools/build_kb.py depuis kb/rules/. -->

## GS301

**Relecture d’un fichier invariant**

io · major · heuristic · n ouvertures et parsings → 1 par version

**Pourquoi** - Même avec le cache de pages OS, reprendre un chemin, ouvrir, lire, décoder et parser implique des syscalls et des allocations. Une configuration lue par requête répète ce coût au débit du service.

**Correction** - Charger un instantané au démarrage ou hors boucle et le passer au consommateur. Prévoir un rechargement atomique par version si le fichier peut changer.

**Quand conserver le code** - Un fichier modifié à chaque requête, des droits dépendant de l’utilisateur ou un outil CLI ponctuel peuvent rendre la relecture nécessaire.

**Cas de référence**

- [c/GS301-survey-calibration](../../../../../dataset/cases/c/GS301-survey-calibration)
- [cpp/GS301-camera-calibration](../../../../../dataset/cases/cpp/GS301-camera-calibration)
- [php/GS301-probe-calibration-file](../../../../../dataset/cases/php/GS301-probe-calibration-file)
- [python/GS301-reopen-config](../../../../../dataset/cases/python/GS301-reopen-config)

**csharp**

Avant

```csharp
foreach (var row in rows) Process(row, File.ReadAllText(path));
```

Après

```csharp
var settings = File.ReadAllText(path);
foreach (var row in rows) Process(row, settings);
```

**go**

Avant

```go
for _, row := range rows {
    settings, err := os.ReadFile(path)
    if err != nil { return err }
    process(row, settings)
}
```

Après

```go
settings, err := os.ReadFile(path)
if err != nil { return err }
for _, row := range rows { process(row, settings) }
```

**java**

Avant

```java
for (var row : rows) process(row, Files.readString(path));
```

Après

```java
String settings = Files.readString(path);
for (var row : rows) process(row, settings);
```

**javascript**

Avant

```javascript
for (const row of rows) process(row, await readFile(file, 'utf8'));
```

Après

```javascript
const settings = await readFile(file, 'utf8');
for (const row of rows) process(row, settings);
```

**php**

Avant

```php
foreach ($rows as $row) process($row, file_get_contents($path));
```

Après

```php
$settings = file_get_contents($path);
foreach ($rows as $row) process($row, $settings);
```

**python**

Avant

```python
for row in rows:
    process(row, Path('settings.json').read_text(encoding='utf-8'))
```

Après

```python
settings = Path('settings.json').read_text(encoding='utf-8')
for row in rows:
    process(row, settings)
```

**rust**

Avant

```rust
for row in rows { process(row, &std::fs::read_to_string(path)?); }
```

Après

```rust
let settings = std::fs::read_to_string(path)?;
for row in rows { process(row, &settings); }
```

**typescript**

Avant

```typescript
for (const row of rows) process(row, await readFile(path, 'utf8'));
```

Après

```typescript
const settings: string = await readFile(path, 'utf8');
for (const row of rows) process(row, settings);
```

## GS302

**E/S unitaires sans tampon**

io · major · static · n appels → environ n / taille du tampon

**Pourquoi** - Lire ou écrire chaque octet directement multiplie les transitions noyau et les copies. Un tampon de 8 Kio peut agréger jusqu’à 8 192 appels unitaires en un seul.

**Correction** - Utiliser les flux bufferisés ou écrire un bloc complet. Vider explicitement aux frontières de protocole et vérifier les erreurs de flush ou fermeture.

**Quand conserver le code** - Un dialogue interactif ou un accusé de réception doit sortir immédiatement. Vérifier si le flux sous-jacent est déjà bufferisé et distinguer flush et durabilité.

**Cas de référence**

- [csharp/GS302-telemetry-file-buffer](../../../../../dataset/cases/csharp/GS302-telemetry-file-buffer)
- [java/GS302-telemetry-file-buffer](../../../../../dataset/cases/java/GS302-telemetry-file-buffer)

**csharp**

Avant

```csharp
using var output = new FileStream(path, FileMode.Create, FileAccess.Write, FileShare.None, 1);
foreach (byte b in payload) output.WriteByte(b);
```

Après

```csharp
using var output = File.Create(path);
output.Write(payload);
```

**go**

Avant

```go
for _, b := range payload {
    if _, err := f.Write([]byte{b}); err != nil { return err }
}
```

Après

```go
out := bufio.NewWriter(f)
for _, b := range payload {
    if err := out.WriteByte(b); err != nil { return err }
}
return out.Flush()
```

**java**

Avant

```java
try (var out = Files.newOutputStream(path)) {
    for (byte b : payload) out.write(b);
}
```

Après

```java
try (var out = Files.newOutputStream(path)) { out.write(payload); }
```

**python**

Avant

```python
with open(path, 'wb', buffering=0) as out:
    for byte in payload: out.write(bytes([byte]))
```

Après

```python
with open(path, 'wb') as out:
    out.write(payload)
```

**rust**

Avant

```rust
for b in payload { file.write_all(&[b])?; }
```

Après

```rust
let mut out = std::io::BufWriter::new(file);
for b in payload { out.write_all(&[b])?; }
out.flush()?;
```

## GS303

**E/S synchrone dans un contexte asynchrone**

io · major · heuristic · Blocage par opération → attente non bloquante ou déportée

**Pourquoi** - Un appel synchrone monopolise le thread de la boucle ou un worker pendant une E/S. En Node, 50 ms de lecture bloquante retardent pendant 50 ms tous les callbacks de la boucle.

**Correction** - Employer une API async et propager l’annulation. Déporter une bibliothèque synchrone dans un pool borné si aucune API async n’existe. Mesurer la saturation et les latences p95.

**Quand conserver le code** - La lecture d’initialisation avant le service est rarement critique. Une opération CPU coûteuse peut toujours bloquer une boucle même derrière une signature async.

**Références** - 115 BP (RWEB) `RWEB_0086` · Linters `Roslyn:CA1849`

**Cas de référence**

- [javascript/GS303-cockpit-file-handler](../../../../../dataset/cases/javascript/GS303-cockpit-file-handler)

**csharp**

Avant

```csharp
public async Task<string> Report(CancellationToken ct) {
    await AuthorizeAsync(ct);
    return File.ReadAllText(path);
}
```

Après

```csharp
public async Task<string> Report(CancellationToken ct) {
    await AuthorizeAsync(ct);
    return await File.ReadAllTextAsync(path, ct);
}
```

**javascript · Express, readFile de node:fs/promises**

Avant

```javascript
app.get('/report', (req, res) => res.send(readFileSync(path)));
```

Après

```javascript
app.get('/report', async (req, res, next) => {
  try { res.send(await readFile(path)); }
  catch (error) { next(error); }
});
```

**python · Transition via pool, préférer un client async réutilisé**

Avant

```python
async def download(url):
    return requests.get(url, timeout=5).content
```

Après

```python
async def download(url):
    return await asyncio.to_thread(lambda: requests.get(url, timeout=5).content)
```

**typescript · Node.js, readFile de node:fs/promises**

Avant

```typescript
const report = async (path: string) => readFileSync(path, 'utf8');
```

Après

```typescript
const report = async (path: string) => readFile(path, 'utf8');
```

## GS304

**Logs fréquents ou formatés avant filtrage**

io · major · heuristic · n lignes → un résumé ou un échantillon

**Pourquoi** - Une ligne formatée crée des chaînes même si le niveau est filtré. Un niveau actif ajoute verrou, E/S et stockage. À 1 000 lignes/s de 200 octets, la charge brute dépasse 17 Go/jour.

**Correction** - Utiliser le formatage différé ou `LoggerMessage`, garder les calculs coûteux derrière un test du niveau, puis échantillonner ou agréger les événements répétitifs.

**Quand conserver le code** - Les événements d’audit, d’erreur et de sécurité peuvent exiger une ligne individuelle et fiable. Préserver les champs qui servent à corréler et expliquer les incidents.

**Références** - creedengo `GCI111` · 115 BP (RWEB) `RWEB_0087` · Linters `Roslyn:CA1848` `Roslyn:CA1873`

**Cas de référence**

- [javascript/GS304-telemetry-debug-format](../../../../../dataset/cases/javascript/GS304-telemetry-debug-format)
- [php/GS304-telemetry-ingest-logs](../../../../../dataset/cases/php/GS304-telemetry-ingest-logs)
- [python/GS304-eager-logging](../../../../../dataset/cases/python/GS304-eager-logging)

**csharp · Méthode générée dans un type partial**

Avant

```csharp
logger.LogDebug($"Entrée {row.Id}");
```

Après

```csharp
LogEntry(logger, row.Id);
[LoggerMessage(Level = LogLevel.Debug, Message = "Entrée {Id}")]
static partial void LogEntry(ILogger logger, long id);
```

**go**

Avant

```go
slog.Debug(fmt.Sprintf("Entrée %d: %s", row.ID, render(row)))
```

Après

```go
if slog.Default().Enabled(ctx, slog.LevelDebug) {
    slog.DebugContext(ctx, "Entrée", "id", row.ID, "details", render(row))
}
```

**java · SLF4J 2**

Avant

```java
log.debug("Entrée " + row.id() + ": " + render(row));
```

Après

```java
log.atDebug().setMessage("Entrée {}: {}")
    .addArgument(row.id()).addArgument(() -> render(row)).log();
```

**javascript · Pino, résumé quand la trace individuelle est dispensable**

Avant

```javascript
for (const row of rows) logger.debug(`Entrée ${row.id}`);
```

Après

```javascript
logger.debug({ count: rows.length }, 'Entrées traitées');
```

**php · PSR-3, si le rendu complet est dispensable**

Avant

```php
$log->debug('Entrée ' . $row->id . ': ' . render($row));
```

Après

```php
$log->debug('Entrée {id}', ['id' => $row->id]);
```

**python**

Avant

```python
log.debug(f"Entrée {row.id}: {render(row)}")
```

Après

```python
if log.isEnabledFor(logging.DEBUG):
    log.debug("Entrée %s: %s", row.id, render(row))
```

**rust · Export de lot sans affichage interactif**

Avant

```rust
for row in rows {
    println!("{row}");
}
```

Après

```rust
use std::io::{self, BufWriter, Write};
let mut output = BufWriter::new(io::stdout().lock());
for row in rows {
    writeln!(output, "{row}")?;
}
output.flush()?;
```

**typescript · Pino, résumé**

Avant

```typescript
for (const row of rows) logger.debug(`Entrée ${row.id}`);
```

Après

```typescript
logger.debug({ count: rows.length }, 'Entrées traitées');
```

## GS305

**Vidage explicite d'un flux après chaque ligne**

io · minor · heuristic · Un flush par ligne → écritures groupées par le tampon

**Pourquoi** - std::endl insère un saut de ligne et vide le tampon. Sur un flux normalement tamponné, l'utiliser par enregistrement peut transformer une écriture groupée en de nombreux petits appels.

**Correction** - Insérer un caractère de fin de ligne et laisser le tampon agir. Vider le flux à la frontière requise, par exemple à la fin de l'export, et conserver la gestion des erreurs.

**Quand conserver le code** - Conserver le flush pour un protocole interactif, une échéance de visibilité par ligne ou un diagnostic qui doit survivre à un arrêt brutal. Un flux déjà non tamponné ne bénéficiera pas du regroupement.

**Références** - Linters `clang-tidy:performance-avoid-endl` · Autres <https://clang.llvm.org/extra/clang-tidy/checks/performance/avoid-endl.html>

**Cas de référence**

- [cpp/GS305-session-export](../../../../../dataset/cases/cpp/GS305-session-export)

**cpp · out est un std::ofstream**

Avant

```cpp
for (const auto& row : rows) {
    out << row << std::endl;
}
```

Après

```cpp
for (const auto& row : rows) {
    out << row << '\n';
}
out.flush();
```
