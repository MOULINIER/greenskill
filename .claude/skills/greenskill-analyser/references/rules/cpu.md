# Règles GreenSkill · cpu

<!-- Généré par tools/build_kb.py depuis kb/rules/. -->

## GS101

**Concaténation de chaînes dans une boucle**

cpu · major · static · O(n²) → O(n)

**Pourquoi** - Recopier un préfixe croissant à chaque ajout de fragment de taille fixe touche n(n−1)/2 fragments et crée des chaînes temporaires que le GC finit par traiter.

**Correction** - Accumuler les fragments pour joindre une fois ou utiliser un builder. Écrire directement dans un flux si le résultat peut être consommé progressivement.

**Quand conserver le code** - Conserver le code sur une courte séquence. Les ropes de V8, certaines concaténations uniques CPython et l’ajout PHP `.=` sur une chaîne non partagée peuvent déjà éviter la copie systématique. En Rust, l'ajout via += ou via + avec une String déplacée réutilise son tampon.

**Références** - creedengo `GCI105` `GCI75` · Linters `PMD:UseStringBufferForStringAppends` `SpotBugs:SBSC_USE_STRINGBUFFER_CONCATENATION`

**Cas de référence**

- [cpp/GS101-scene-export](../../../../../dataset/cases/cpp/GS101-scene-export)
- [csharp/GS101-rent-receipt-csv](../../../../../dataset/cases/csharp/GS101-rent-receipt-csv)
- [go/GS101-gallery-html](../../../../../dataset/cases/go/GS101-gallery-html) - N=15000 2,59× · N=55000 2,07×
- [java/GS101-session-csv](../../../../../dataset/cases/java/GS101-session-csv)
- [javascript/GS101-catalog-concat](../../../../../dataset/cases/javascript/GS101-catalog-concat) - N=40000 1,73× · N=160000 1,46× · N=320000 1,45×
  - Note du harnais - When all fragments already exist, join can be faster even for a length-only consumer. The generated-row preflight case shows a workload where ropes win.
- [javascript/GS101-catalog-indexing](../../../../../dataset/cases/javascript/GS101-catalog-indexing)
- [javascript/GS101-catalog-length-preflight](../../../../../dataset/cases/javascript/GS101-catalog-length-preflight)
- [php/GS101-exhibit-list-html](../../../../../dataset/cases/php/GS101-exhibit-list-html)
- [python/GS101-string-concat](../../../../../dataset/cases/python/GS101-string-concat)
- [rust/GS101-catalog-labels](../../../../../dataset/cases/rust/GS101-catalog-labels)

Ratio mesuré du temps médian du noyau avant/après, sur paires à checksum égal. [Résultats du harnais](../../../../../bench/results/latest.json)

**csharp**

Avant

```csharp
var output = "";
foreach (var part in parts) output += part;
```

Après

```csharp
var output = string.Concat(parts);
```

**go**

Avant

```go
var out string
for _, part := range parts { out += part }
```

Après

```go
out := strings.Join(parts, "")
```

**java**

Avant

```java
String out = "";
for (String part : parts) out += part;
```

Après

```java
var buffer = new StringBuilder();
for (String part : parts) buffer.append(part);
String out = buffer.toString();
```

**javascript**

Avant

```javascript
let out = '';
for (const part of parts) out += part;
```

Après

```javascript
const out = parts.join('');
```

**php**

Avant

```php
$out = '';
foreach ($parts as $part) { $out = $out . $part; }
```

Après

```php
$out = implode('', $parts);
```

**python**

Avant

```python
out = ""
for part in parts:
    out += part
```

Après

```python
out = "".join(parts)
```

**rust**

Avant

```rust
let mut out = String::new();
for part in parts { out = format!("{out}{part}"); }
```

Après

```rust
let mut out = String::new();
for part in parts { out.push_str(part); }
```

**typescript**

Avant

```typescript
function join(parts: string[]): string {
  let out = '';
  for (const part of parts) out += part;
  return out;
}
```

Après

```typescript
const join = (parts: string[]): string => parts.join('');
```

## GS102

**Recherche linéaire répétée dans une boucle**

cpu · major · static · O(n·m) → O(n+m) en moyenne

**Pourquoi** - Pour n recherches et m clés, une liste sans correspondance coûte n·m comparaisons. Une table de hachage paie la construction une fois puis une recherche amortie constante.

**Correction** - Construire un set hors boucle avec la même égalité. Parcourir la liste initiale si l’ordre ou les doublons en sortie comptent.

**Quand conserver le code** - Sur quelques éléments, avec une seule recherche ou si les premiers éléments répondent presque toujours, la construction et la mémoire du set peuvent dominer.

**Références** - Linters `Ruff:PLR6201` `unicorn/prefer-set-has`

**Cas de référence**

- [c/GS102-archive-watermarks](../../../../../dataset/cases/c/GS102-archive-watermarks)
- [cpp/GS102-visible-meshes](../../../../../dataset/cases/cpp/GS102-visible-meshes)
- [csharp/GS102-licensed-surf-spots](../../../../../dataset/cases/csharp/GS102-licensed-surf-spots)
- [go/GS102-enrolled-sensors](../../../../../dataset/cases/go/GS102-enrolled-sensors)
- [java/GS102-licensed-surf-spots](../../../../../dataset/cases/java/GS102-licensed-surf-spots) - N=1000 2,06× · N=12000 83,4× · N=22000 224×
- [javascript/GS102-session-spot-membership](../../../../../dataset/cases/javascript/GS102-session-spot-membership)
- [php/GS102-authorized-probes](../../../../../dataset/cases/php/GS102-authorized-probes)
- [python/GS102-list-membership](../../../../../dataset/cases/python/GS102-list-membership)
- [typescript/GS102-reef-membership](../../../../../dataset/cases/typescript/GS102-reef-membership) - N=3000 33,5× · N=6500 42× · N=11000 91,3×

Ratio mesuré du temps médian du noyau avant/après, sur paires à checksum égal. [Résultats du harnais](../../../../../bench/results/latest.json)

**csharp**

Avant

```csharp
var hits = items.Where(x => keys.Contains(x)).ToList();
```

Après

```csharp
var keySet = keys.ToHashSet();
var hits = items.Where(keySet.Contains).ToList();
```

**go**

Avant

```go
for _, id := range ids {
    if slices.Contains(keys, id) { emit(id) }
}
```

Après

```go
keySet := make(map[int]struct{}, len(keys))
for _, key := range keys { keySet[key] = struct{}{} }
for _, id := range ids {
    if _, ok := keySet[id]; ok { emit(id) }
}
```

**java**

Avant

```java
var hits = items.stream().filter(keys::contains).toList();
```

Après

```java
var keySet = new HashSet<>(keys);
var hits = items.stream().filter(keySet::contains).toList();
```

**javascript**

Avant

```javascript
const hits = items.filter(item => keys.includes(item));
```

Après

```javascript
const keySet = new Set(keys);
const hits = items.filter(item => keySet.has(item));
```

**php · Clés PHP entières uniquement**

Avant

```php
foreach ($items as $item) {
    if (in_array($item, $ids, true)) { emit($item); }
}
```

Après

```php
$lookup = array_fill_keys($ids, true);
foreach ($items as $item) {
    if (isset($lookup[$item])) { emit($item); }
}
```

**python**

Avant

```python
hits = [item for item in items if item in keys]
```

Après

```python
key_set = set(keys)
hits = [item for item in items if item in key_set]
```

**rust**

Avant

```rust
fn filter_items(items: &[u32], keys: &[u32]) -> Vec<u32> {
    items.iter().filter(|x| keys.contains(*x)).copied().collect()
}
```

Après

```rust
fn filter_items(items: &[u32], keys: &[u32]) -> Vec<u32> {
    let key_set: std::collections::HashSet<_> = keys.iter().copied().collect();
    items.iter().filter(|x| key_set.contains(*x)).copied().collect()
}
```

**typescript**

Avant

```typescript
const hasAll = (tags: string[], keys: string[]) =>
  tags.every(tag => keys.includes(tag));
```

Après

```typescript
function hasAll(tags: string[], keys: string[]) {
  const keySet = new Set(keys);
  return tags.every(tag => keySet.has(tag));
}
```

## GS103

**Construction de regex dans une boucle**

cpu · major · static · n constructions → 1

**Pourquoi** - La compilation analyse le motif et alloue les structures de l’automate. Répéter un motif invariant répète ce travail jusqu’à n fois selon le moteur et son cache.

**Correction** - Compiler ou construire une fois hors boucle. Réinitialiser `lastIndex` ou éviter le flag `g`/`y` pour un test indépendant en JS. Réserver un cache borné aux motifs dynamiques récurrents.

**Quand conserver le code** - CPython et PHP mettent des motifs récents en cache. Un motif par entrée, ou un état de matcher propre à chaque entrée, interdit de remonter sans vérifier la sémantique.

**Références** - creedengo `GCI77` · Linters `SpotBugs:IIL_PATTERN_COMPILE_IN_LOOP` `staticcheck:SA6000`

**Cas de référence**

- [cpp/GS103-object-names](../../../../../dataset/cases/cpp/GS103-object-names)
- [csharp/GS103-exhibit-code-regex](../../../../../dataset/cases/csharp/GS103-exhibit-code-regex)
- [go/GS103-telemetry-frame-regexp](../../../../../dataset/cases/go/GS103-telemetry-frame-regexp)
- [java/GS103-exhibit-code-regex](../../../../../dataset/cases/java/GS103-exhibit-code-regex)
- [javascript/GS103-sensor-label-regex](../../../../../dataset/cases/javascript/GS103-sensor-label-regex)
- [python/GS103-regex-catalogue](../../../../../dataset/cases/python/GS103-regex-catalogue)

**csharp**

Avant

```csharp
foreach (var code in codes)
    if (new Regex(@"\A[A-Z]{2}\d+\z").IsMatch(code)) Emit(code);
```

Après

```csharp
var pattern = new Regex(@"\A[A-Z]{2}\d+\z");
foreach (var code in codes)
    if (pattern.IsMatch(code)) Emit(code);
```

**go**

Avant

```go
for _, code := range codes {
    if regexp.MustCompile(`^[A-Z]{2}\d+$`).MatchString(code) { emit(code) }
}
```

Après

```go
pattern := regexp.MustCompile(`^[A-Z]{2}\d+$`)
for _, code := range codes {
    if pattern.MatchString(code) { emit(code) }
}
```

**java**

Avant

```java
for (String code : codes) {
    if (Pattern.matches("[A-Z]{2}\\d+", code)) emit(code);
}
```

Après

```java
var pattern = Pattern.compile("[A-Z]{2}\\d+");
for (String code : codes) {
    if (pattern.matcher(code).matches()) emit(code);
}
```

**javascript**

Avant

```javascript
for (const code of codes) {
  if (new RegExp('^[A-Z]{2}\\d+$').test(code)) emit(code);
}
```

Après

```javascript
const pattern = /^[A-Z]{2}\d+$/;
for (const code of codes) {
  if (pattern.test(code)) emit(code);
}
```

**php**

Avant

```php
foreach ($codes as $code) {
    if (preg_match('/\A' . preg_quote($prefix, '/') . '\d+\z/', $code)) emit($code);
}
```

Après

```php
$pattern = '/\A' . preg_quote($prefix, '/') . '\d+\z/';
foreach ($codes as $code) {
    if (preg_match($pattern, $code)) emit($code);
}
```

**python**

Avant

```python
for code in codes:
    if re.compile(r"[A-Z]{2}\d+").fullmatch(code):
        emit(code)
```

Après

```python
pattern = re.compile(r"[A-Z]{2}\d+")
for code in codes:
    if pattern.fullmatch(code):
        emit(code)
```

**typescript**

Avant

```typescript
const matching = (codes: string[], expr: string) =>
  codes.filter(code => new RegExp(expr).test(code));
```

Après

```typescript
function matching(codes: string[], expr: string) {
  const pattern = new RegExp(expr);
  return codes.filter(code => pattern.test(code));
}
```

## GS104

**Calcul invariant coûteux dans la condition de boucle**

cpu · major · heuristic · (n+1) évaluations → 1

**Pourquoi** - Une condition de `for` est réévaluée avant chaque tour. Si elle relance un parcours, une requête DOM un `strlen` C ou un `count()` ORM, l’opération entière peut être répétée n+1 fois.

**Correction** - Sortir uniquement le calcul pur qui dépend de données stables. Utiliser une propriété de taille constante quand elle existe et préférer l’itération directe lorsque l’indice est inutile.

**Quand conserver le code** - `strlen` sur une chaîne et `count` sur un tableau PHP sont constants. Conserver une condition dynamique si la chaîne, le DOM ou la collection peut changer. En C et C++, le compilateur peut déjà sortir le calcul de la boucle en mode optimisé si la chaîne est prouvée invariante.

**Références** - creedengo `GCI3` `GCI69`

**Cas de référence**

- [c/GS104-copy-transcript](../../../../../dataset/cases/c/GS104-copy-transcript)
- [php/GS104-reading-count](../../../../../dataset/cases/php/GS104-reading-count)

**c**

Avant

```c
for (size_t i = 0; i < strlen(text); ++i) {
    fputc(text[i], stream);
}
```

Après

```c
const size_t length = strlen(text);
for (size_t i = 0; i < length; ++i) {
    fputc(text[i], stream);
}
```

**cpp**

Avant

```cpp
for (std::size_t i = 0; i < std::wcslen(text); ++i) {
    write_character(text[i]);
}
```

Après

```cpp
const auto length = std::wcslen(text);
for (std::size_t i = 0; i < length; ++i) {
    write_character(text[i]);
}
```

**csharp**

Avant

```csharp
for (int i = 0; i < entries.Where(IsActive).Count(); i++) Emit(i);
```

Après

```csharp
int total = entries.Count(IsActive);
for (int i = 0; i < total; i++) Emit(i);
```

**go**

Avant

```go
for i := 0; i < countActive(rows); i++ { emit(i) }
```

Après

```go
total := countActive(rows)
for i := 0; i < total; i++ { emit(i) }
```

**java**

Avant

```java
for (int i = 0; i < rows.stream().filter(Row::active).count(); i++) emit(i);
```

Après

```java
long total = rows.stream().filter(Row::active).count();
for (long i = 0; i < total; i++) emit(i);
```

**javascript**

Avant

```javascript
for (let i = 0; i < root.querySelectorAll('li').length; i++) emit(i);
```

Après

```javascript
const total = root.querySelectorAll('li').length;
for (let i = 0; i < total; i++) emit(i);
```

**php · Laravel**

Avant

```php
for ($i = 0; $i < $query->count(); ++$i) { emit($i); }
```

Après

```php
$total = $query->count();
for ($i = 0; $i < $total; ++$i) { emit($i); }
```

**rust**

Avant

```rust
let mut i = 0;
while i < rows.iter().filter(|row| row.active).count() { emit(i); i += 1; }
```

Après

```rust
let total = rows.iter().filter(|row| row.active).count();
for i in 0..total { emit(i); }
```

**typescript**

Avant

```typescript
for (let i = 0; i < items.filter(isActive).length; i++) emit(i);
```

Après

```typescript
const total = items.filter(isActive).length;
for (let i = 0; i < total; i++) emit(i);
```

## GS105

**Jointure par boucles imbriquées**

cpu · major · static · O(n·m) → O(n+m+k) en moyenne

**Pourquoi** - Pour n lignes et m clés de référence, tester chaque paire multiplie le travail. Un index hash évite les paires incompatibles et ne parcourt que les k correspondances produites.

**Correction** - Indexer par clé une fois. Si la clé de droite se répète, indexer par groupe et garder l’ordre du groupe. Les exemples supposent des clés de droite uniques.

**Quand conserver le code** - Petites tables, faible taux de réutilisation, jointure non équi ou table trop grande pour la mémoire. Des données triées permettent aussi une jointure par fusion.

**Cas de référence**

- [go/GS105-exhibit-room-join](../../../../../dataset/cases/go/GS105-exhibit-room-join)
- [javascript/GS105-room-exhibit-join](../../../../../dataset/cases/javascript/GS105-room-exhibit-join)
- [python/GS105-exhibit-room-join](../../../../../dataset/cases/python/GS105-exhibit-room-join)

**csharp**

Avant

```csharp
foreach (var order in orders)
    foreach (var c in customers)
        if (c.Id == order.CustomerId) Emit(order, c);
```

Après

```csharp
foreach (var pair in orders.Join(customers,
    o => o.CustomerId, c => c.Id, (o, c) => (o, c)))
    Emit(pair.o, pair.c);
```

**go**

Avant

```go
for _, o := range orders {
    for _, c := range customers {
        if c.ID == o.CustomerID { emit(o, c) }
    }
}
```

Après

```go
byID := make(map[int]Customer, len(customers))
for _, c := range customers { byID[c.ID] = c }
for _, o := range orders {
    if c, ok := byID[o.CustomerID]; ok { emit(o, c) }
}
```

**java**

Avant

```java
for (Order order : orders)
    for (Customer c : customers)
        if (c.id() == order.customerId()) emit(order, c);
```

Après

```java
var byId = new HashMap<Long, Customer>();
for (Customer c : customers) byId.put(c.id(), c);
for (Order order : orders) {
    var c = byId.get(order.customerId());
    if (c != null) emit(order, c);
}
```

**javascript**

Avant

```javascript
for (const order of orders) {
  for (const c of customers) if (c.id === order.customerId) emit(order, c);
}
```

Après

```javascript
const byId = new Map(customers.map(c => [c.id, c]));
for (const order of orders) {
  const c = byId.get(order.customerId);
  if (c !== undefined) emit(order, c);
}
```

**php**

Avant

```php
foreach ($orders as $order) {
    foreach ($customers as $c) {
        if ($c->id === $order->customer_id) emit($order, $c);
    }
}
```

Après

```php
$byId = array_column($customers, null, 'id');
foreach ($orders as $order) {
    if (isset($byId[$order->customer_id])) emit($order, $byId[$order->customer_id]);
}
```

**python**

Avant

```python
for order in orders:
    for customer in customers:
        if customer.id == order.customer_id:
            emit(order, customer)
```

Après

```python
by_id = {customer.id: customer for customer in customers}
for order in orders:
    if order.customer_id in by_id:
        emit(order, by_id[order.customer_id])
```

**rust**

Avant

```rust
for o in &orders {
    for c in &customers { if c.id == o.customer_id { emit(o, c); } }
}
```

Après

```rust
let by_id: std::collections::HashMap<_, _> = customers.iter().map(|c| (c.id, c)).collect();
for o in &orders {
    if let Some(c) = by_id.get(&o.customer_id) { emit(o, c); }
}
```

**typescript**

Avant

```typescript
for (const order of orders) {
  for (const c of customers) if (c.id === order.customerId) emit(order, c);
}
```

Après

```typescript
const byId = new Map<number, Customer>(customers.map(c => [c.id, c]));
for (const order of orders) {
  const c = byId.get(order.customerId);
  if (c !== undefined) emit(order, c);
}
```

## GS106

**Tri complet pour extraire un extrême**

cpu · major · static · O(n log n) → O(n)

**Pourquoi** - Un tri ordonne toutes les paires nécessaires et peut allouer une copie alors qu’une seule valeur intéresse le consommateur. Un parcours suffit avec au plus n−1 comparaisons.

**Correction** - Utiliser min/max ou une recherche directe. Préserver le comportement sur vide, les égalités, les NaN et les effets de bord. Pour k résultats, envisager un tas borné.

**Quand conserver le code** - Un tri déjà nécessaire pour le rendu ou un index qui fournit le premier résultat a un coût réutilisable. Certains runtimes ont un chemin rapide pour des combinaisons tri/premier.

**Références** - Linters `Ruff:FURB192`

**Cas de référence**

- [csharp/GS106-coolest-sensor-reading](../../../../../dataset/cases/csharp/GS106-coolest-sensor-reading) - N=50000 1,36× · N=500000 1,59× · N=2000000 1,58×
  - Note du harnais - The .NET 10 LINQ iterator handles OrderBy(...).First() with a single scan; this comparison does not imply a full sort.
- [javascript/GS106-peak-gust](../../../../../dataset/cases/javascript/GS106-peak-gust)
- [python/GS106-sort-for-minimum](../../../../../dataset/cases/python/GS106-sort-for-minimum)

Ratio mesuré du temps médian du noyau avant/après, sur paires à checksum égal. [Résultats du harnais](../../../../../bench/results/latest.json)

**csharp**

Avant

```csharp
var best = scores.OrderBy(x => x).ToArray()[0];
```

Après

```csharp
var best = scores.Min();
```

**go**

Avant

```go
ordered := slices.Clone(scores)
slices.Sort(ordered)
best := ordered[0]
```

Après

```go
best := slices.Min(scores)
```

**java**

Avant

```java
int best = scores.stream().sorted().findFirst().orElseThrow();
```

Après

```java
int best = scores.stream().min(Integer::compareTo).orElseThrow();
```

**javascript · Entrée non vide, nombres finis**

Avant

```javascript
const best = [...times].sort((a, b) => a - b)[0];
```

Après

```javascript
const best = times.reduce((a, b) => Math.min(a, b), Infinity);
```

**php · Valeurs entières et entrée non vide**

Avant

```php
sort($scores, SORT_NUMERIC);
$best = $scores[0];
```

Après

```php
$best = min($scores);
```

**python**

Avant

```python
fastest = sorted(times)[0]
```

Après

```python
fastest = min(times)
```

**rust**

Avant

```rust
let mut ordered = scores.clone();
ordered.sort_unstable();
let best = ordered.first().copied();
```

Après

```rust
let best = scores.iter().copied().min();
```

**sql · PostgreSQL, conserver l’absence de ligne sur entrée vide**

Avant

```sql
SELECT score FROM results WHERE score IS NOT NULL ORDER BY score LIMIT 1;
```

Après

```sql
SELECT min_score FROM (SELECT MIN(score) AS min_score FROM results) AS summary
WHERE min_score IS NOT NULL;
```

**typescript**

Avant

```typescript
const smallest = (xs: number[]) => xs.slice().sort((a, b) => a - b)[0];
```

Après

```typescript
const smallest = (xs: number[]) =>
  xs.length ? xs.reduce((a, b) => Math.min(a, b)) : undefined;
```

## GS107

**Énumérations multiples et matérialisation LINQ/Stream**

cpu · major · static · n éléments → au plus 1 pour l’existence

**Pourquoi** - `Count` sur une source différée peut consommer toute la séquence. `ToList` alloue et copie l’ensemble, et régénérer la séquence peut répéter l’E/S ou une projection coûteuse.

**Correction** - Utiliser `Any`/`anyMatch` pour un test et une propriété `Count` sur une collection. Matérialiser une fois uniquement si un instantané réutilisé est voulu.

**Quand conserver le code** - Conserver une liste si l’appelant a besoin d’indexation ou d’une vue stable. `Count()` sait reconnaître certaines collections de taille connue.

**Références** - Linters `Roslyn:CA1827` `Roslyn:CA1829` `Roslyn:CA1851`

**Cas de référence**

- [csharp/GS107-calibrated-feed](../../../../../dataset/cases/csharp/GS107-calibrated-feed)
- [csharp/GS107-telemetry-exists](../../../../../dataset/cases/csharp/GS107-telemetry-exists)

**csharp**

Avant

```csharp
if (rows.Where(IsActive).Count() > 0) Notify();
```

Après

```csharp
if (rows.Any(IsActive)) Notify();
```

**java**

Avant

```java
if (rows.stream().filter(Row::active).toList().size() > 0) notifyUsers();
```

Après

```java
if (rows.stream().anyMatch(Row::active)) notifyUsers();
```

## GS108

**Exceptions comme contrôle de flux répétitif**

cpu · major · heuristic · Coût proportionnel au taux d’échec

**Pourquoi** - Créer une exception capture souvent une pile, alloue des objets et déroule des cadres. Dix mille valeurs invalides peuvent donc produire dix mille captures de pile.

**Correction** - Préférer une API de conversion sans exception ou reconnaître le format attendu et les bornes avant conversion. Garder la gestion des échecs rares réels.

**Quand conserver le code** - Si la réussite domine, essayer puis gérer l’exception peut être pertinent, en particulier en Python. Une validation redondante peut faire deux parcours ou rejeter des formats valides.

**Références** - creedengo `GCI109` · Linters `Ruff:PERF203`

**Cas de référence**

- [csharp/GS108-sensor-voltage-parse](../../../../../dataset/cases/csharp/GS108-sensor-voltage-parse)
- [java/GS108-sensor-voltage-parse](../../../../../dataset/cases/java/GS108-sensor-voltage-parse)

**csharp**

Avant

```csharp
foreach (var field in fields) {
    int value;
    try { value = int.Parse(field); }
    catch (FormatException) { continue; }
    catch (OverflowException) { continue; }
    Emit(value);
}
```

Après

```csharp
foreach (var field in fields)
    if (int.TryParse(field, out int value)) Emit(value);
```

**java · Guava, entrée ASCII sans signe +**

Avant

```java
for (String field : fields) {
    int number;
    try { number = Integer.parseInt(field); }
    catch (NumberFormatException ignored) { continue; }
    emit(number);
}
```

Après

```java
for (String field : fields) {
    var number = com.google.common.primitives.Ints.tryParse(field);
    if (number != null) emit(number);
}
```

**python**

Avant

```python
for field in fields:
    try:
        value = states[field]
    except KeyError:
        continue
    emit(value)
```

Après

```python
missing = object()
for field in fields:
    value = states.get(field, missing)
    if value is not missing:
        emit(value)
```

## GS109

**Boxing en boucle chaude**

cpu · major · heuristic · Jusqu’à n objets enveloppes évitables

**Pourquoi** - Boxer un nombre stocke une valeur primitive dans un objet ou une représentation d’interface. Les objets qui échappent à la boucle ajoutent allocations, indirections et trafic GC.

**Correction** - Conserver un tableau de primitives, une collection générique .NET ou les streams primitifs Java. Convertir seulement à la frontière qui exige des objets.

**Quand conserver le code** - Les petites valeurs peuvent utiliser un cache de wrappers Java. Le compilateur JIT peut éliminer un objet local et certains contrats exigent l’identité, `null` ou des objets.

**Cas de référence**

- [csharp/GS109-boxed-session-durations](../../../../../dataset/cases/csharp/GS109-boxed-session-durations)
- [java/GS109-boxed-receipt-total](../../../../../dataset/cases/java/GS109-boxed-receipt-total)

**csharp**

Avant

```csharp
var counts = new System.Collections.ArrayList();
foreach (int value in values) counts.Add(value);
```

Après

```csharp
var counts = new List<int>();
foreach (int value in values) counts.Add(value);
```

**java**

Avant

```java
List<Integer> counts = new ArrayList<>();
for (int value : values) counts.add(value);
```

Après

```java
int[] counts = values.clone();
```

## GS110

**Objet coûteux instancié dans une boucle**

cpu · major · heuristic · n initialisations → 1

**Pourquoi** - Construire un formateur localisé ou un sérialiseur peut charger des tables, peupler des caches et multiplier les allocations. Avec des réglages stables, n appels refont une partie de l’initialisation.

**Correction** - Réutiliser par configuration stable, avec une durée de vie compatible avec le thread et les mutations. Préférer une fonction stateless ou un objet immutable.

**Quand conserver le code** - Un générateur aléatoire peut porter une graine ou un état propre à l’appel. `SimpleDateFormat` n’est pas thread-safe et un pool d’objets bon marché peut coûter plus cher.

**Références** - Linters `PMD:AvoidInstantiatingObjectsInLoops` `Roslyn:CA1869`

**Cas de référence**

- [csharp/GS110-receipt-json-options](../../../../../dataset/cases/csharp/GS110-receipt-json-options)
- [java/GS110-session-date-formatter](../../../../../dataset/cases/java/GS110-session-date-formatter)
- [javascript/GS110-swell-number-format](../../../../../dataset/cases/javascript/GS110-swell-number-format)
- [python/GS110-decimal-context](../../../../../dataset/cases/python/GS110-decimal-context)

**csharp**

Avant

```csharp
foreach (var entry in entries)
    Emit(JsonSerializer.Serialize(entry, new JsonSerializerOptions()));
```

Après

```csharp
var options = new JsonSerializerOptions();
foreach (var entry in entries)
    Emit(JsonSerializer.Serialize(entry, options));
```

**go**

Avant

```go
for _, data := range blocks {
    h := sha256.New()
    h.Write(data)
    emit(h.Sum(nil))
}
```

Après

```go
for _, data := range blocks {
    digest := sha256.Sum256(data)
    emit(digest[:])
}
```

**java · Jackson**

Avant

```java
for (Entry entry : entries) emit(new ObjectMapper().writeValueAsString(entry));
```

Après

```java
var mapper = new ObjectMapper();
for (Entry entry : entries) emit(mapper.writeValueAsString(entry));
```

**javascript**

Avant

```javascript
const out = prices.map(p => new Intl.NumberFormat('fr-FR', options).format(p));
```

Après

```javascript
const format = new Intl.NumberFormat('fr-FR', options);
const out = prices.map(p => format.format(p));
```

**php**

Avant

```php
foreach ($prices as $price) {
    emit((new NumberFormatter('fr_FR', NumberFormatter::DECIMAL))->format($price));
}
```

Après

```php
$format = new NumberFormatter('fr_FR', NumberFormatter::DECIMAL);
foreach ($prices as $price) emit($format->format($price));
```

**python**

Avant

```python
for dt in dates:
    zone = ZoneInfo.no_cache("Europe/Paris")
    emit(dt.astimezone(zone))
```

Après

```python
zone = ZoneInfo("Europe/Paris")
for dt in dates:
    emit(dt.astimezone(zone))
```

**rust · crate regex**

Avant

```rust
for code in codes { if Regex::new(expr)?.is_match(code) { emit(code); } }
```

Après

```rust
let pattern = Regex::new(expr)?;
for code in codes { if pattern.is_match(code) { emit(code); } }
```

**typescript**

Avant

```typescript
const out = prices.map((p: number) => new Intl.NumberFormat('fr-FR', options).format(p));
```

Après

```typescript
const format = new Intl.NumberFormat('fr-FR', options);
const out = prices.map((p: number) => format.format(p));
```

## GS111

**Récursion sur sous-problèmes répétés**

cpu · major · heuristic · Fibonacci naïf O(φⁿ) → O(n)

**Pourquoi** - Les sous-problèmes identiques forment un graphe mais la récursion naïve reconstruit un arbre d’appels. Fibonacci recalcule chaque branche de taille n−2 et croît exponentiellement.

**Correction** - Mémoriser par état stable ou calculer dans l’ordre des dépendances. Pour Fibonacci, une itération avec deux accumulateurs suffit.

**Quand conserver le code** - Si les sous-problèmes sont disjoints ou modifiés par des effets de bord, un cache ne se justifie pas. Les exemples supposent un entier n positif ou nul. Contrôler le dépassement sur les entiers de taille fixe.

**Cas de référence**

- [python/GS111-route-count](../../../../../dataset/cases/python/GS111-route-count) - N=30 186× · N=240 881× · N=450 1,16e+03×
  - Note du harnais - The cached variant clears the map at each benchmark iteration.

Ratio mesuré du temps médian du noyau avant/après, sur paires à checksum égal. [Résultats du harnais](../../../../../bench/results/latest.json)

**csharp**

Avant

```csharp
static long Fib(int n) => n < 2 ? n : Fib(n-1) + Fib(n-2);
```

Après

```csharp
static long Fib(int n) {
    long a = 0, b = 1;
    for (int i = 0; i < n; i++) (a, b) = (b, a+b);
    return a;
}
```

**go**

Avant

```go
func fib(n int) int {
    if n < 2 { return n }; return fib(n-1) + fib(n-2)
}
```

Après

```go
func fib(n int) int {
    a, b := 0, 1
    for range n { a, b = b, a+b }
    return a
}
```

**java**

Avant

```java
static long fib(int n) { return n < 2 ? n : fib(n-1) + fib(n-2); }
```

Après

```java
static long fib(int n) {
    long a = 0, b = 1;
    for (int i = 0; i < n; i++) { long next = a+b; a = b; b = next; }
    return a;
}
```

**javascript**

Avant

```javascript
function fib(n) { return n < 2 ? n : fib(n-1) + fib(n-2); }
```

Après

```javascript
function fib(n) {
  let a = 0, b = 1;
  for (let i = 0; i < n; i++) [a, b] = [b, a + b];
  return a;
}
```

**php**

Avant

```php
function fib(int $n): int {
    return $n < 2 ? $n : fib($n-1) + fib($n-2);
}
```

Après

```php
function fib(int $n): int {
    [$a, $b] = [0, 1];
    for ($i = 0; $i < $n; ++$i) [$a, $b] = [$b, $a+$b];
    return $a;
}
```

**python**

Avant

```python
def fib(n):
    return n if n < 2 else fib(n-1) + fib(n-2)
```

Après

```python
def fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
```

**rust**

Avant

```rust
fn fib(n: u32) -> u64 {
    if n < 2 { n.into() } else { fib(n-1) + fib(n-2) }
}
```

Après

```rust
fn fib(n: u32) -> u64 {
    let (mut a, mut b) = (0, 1);
    for _ in 0..n { (a, b) = (b, a+b); }
    a
}
```

**typescript**

Avant

```typescript
function fib(n: number): number {
  return n < 2 ? n : fib(n-1) + fib(n-2);
}
```

Après

```typescript
function fib(n: number): number {
  let a = 0, b = 1;
  for (let i = 0; i < n; i++) [a, b] = [b, a + b];
  return a;
}
```

## GS113

**Copie profonde répétée d’objets**

cpu · major · heuristic · O(taille du graphe) → O(taille du chemin modifié)

**Pourquoi** - Sérialiser puis relire parcourt deux fois les données et réserve un tampon texte. En boucle, copier tout le graphe multiplie son coût et peut modifier types, valeurs ou identité.

**Correction** - Projeter les champs nécessaires ou copier seulement le chemin modifié si les branches partagées restent immuables. Si le graphe doit être isolé, choisir une primitive de copie adaptée.

**Quand conserver le code** - Un instantané indépendant qui sera muté en profondeur exige une vraie copie. `structuredClone` et la sérialisation JSON couvrent des types différents.

**Cas de référence**

- [javascript/GS113-calibration-copy](../../../../../dataset/cases/javascript/GS113-calibration-copy)
- [javascript/GS113-calibration-snapshot](../../../../../dataset/cases/javascript/GS113-calibration-snapshot)
- [python/GS113-deepcopy](../../../../../dataset/cases/python/GS113-deepcopy)

**javascript**

Avant

```javascript
const rows = names.map(name => {
  const row = JSON.parse(JSON.stringify(template));
  row.owner.name = name;
  return row;
});
```

Après

```javascript
const rows = names.map(name => ({
  ...template, owner: { ...template.owner, name }
}));
```

**python**

Avant

```python
for name in names:
    row = copy.deepcopy(template)
    row['owner']['name'] = name
    emit(row)
```

Après

```python
for name in names:
    row = {**template, 'owner': {**template['owner'], 'name': name}}
    emit(row)
```

**typescript**

Avant

```typescript
function rename(row: Row, name: string): Row {
  const copy: Row = JSON.parse(JSON.stringify(row));
  copy.owner.name = name;
  return copy;
}
```

Après

```typescript
const rename = (row: Row, name: string): Row =>
  ({ ...row, owner: { ...row.owner, name } });
```

## GS114

**Accumulation par recopie de collection**

cpu · major · static · O(n²) → O(n) amorti

**Pourquoi** - Spread, `concat` et `+` construisent un nouveau tableau. Chaque étape recopie le préfixe, soit environ n²/2 emplacements pour n ajouts unitaires.

**Correction** - Muter un accumulateur local avec `append`/`push` ou produire directement une collection avec `map`/compréhension. Publier l’instantané une fois en sortie.

**Quand conserver le code** - Une mise à jour immutable isolée pour React ou un historique des versions exige de conserver les anciennes valeurs. Pour un historique long, utiliser une structure persistante.

**Références** - Linters `Ruff:RUF017`

**Cas de référence**

- [javascript/GS114-session-duration-list](../../../../../dataset/cases/javascript/GS114-session-duration-list)
- [python/GS114-list-copy](../../../../../dataset/cases/python/GS114-list-copy)
- [typescript/GS114-session-record](../../../../../dataset/cases/typescript/GS114-session-record)

**javascript**

Avant

```javascript
const all = chunks.reduce((acc, chunk) => [...acc, ...chunk], []);
```

Après

```javascript
const all = chunks.flat();
```

**python**

Avant

```python
out = []
for value in values:
    out = out + [transform(value)]
```

Après

```python
out = [transform(value) for value in values]
```

**typescript**

Avant

```typescript
const out = values.reduce<number[]>((acc, v) => [...acc, v * 2], []);
```

Après

```typescript
const out: number[] = values.map(v => v * 2);
```

## GS115

**Retrait ou insertion répétée en tête de liste**

cpu · major · static · O(n²) → O(n)

**Pourquoi** - Une liste ou un tableau contigu déplace les références après le premier emplacement. Vider par la tête peut déplacer jusqu’à n(n−1)/2 emplacements.

**Correction** - Utiliser `deque`/`ArrayDeque` ou un indice de lecture. Pour une file JS longue, libérer les références consommées et compacter ou utiliser un tampon circulaire.

**Quand conserver le code** - Une file de taille bornée à quelques éléments ou des runtimes avec une optimisation de `shift` peuvent rendre le coût négligeable.

**Références** - creedengo `GCI108`

**Cas de référence**

- [java/GS115-telemetry-queue](../../../../../dataset/cases/java/GS115-telemetry-queue)
- [javascript/GS115-gallery-breadth-first](../../../../../dataset/cases/javascript/GS115-gallery-breadth-first)
- [python/GS115-list-queue](../../../../../dataset/cases/python/GS115-list-queue)

**java · File sans null, source jetée après construction**

Avant

```java
while (!pending.isEmpty()) handle(pending.remove(0));
```

Après

```java
var queue = new ArrayDeque<>(pending);
while (!queue.isEmpty()) handle(queue.removeFirst());
```

**javascript · Parcours sans observation ni mutation de pending par handle**

Avant

```javascript
while (pending.length) handle(pending.shift());
```

Après

```javascript
for (let head = 0; head < pending.length; head++) handle(pending[head]);
pending.length = 0;
```

**python**

Avant

```python
while pending:
    process(pending.pop(0))
```

Après

```python
from collections import deque
queue = deque(pending)
while queue:
    process(queue.popleft())
```

**typescript · Drain sans ajouts concurrents ni observation de la file**

Avant

```typescript
function drain(events: Event[]) {
  while (events.length) handle(events.shift()!);
}
```

Après

```typescript
function drain(events: Event[]) {
  for (const event of events) handle(event);
  events.length = 0;
}
```

## GS117

**Copie d'un conteneur en paramètre de lecture**

cpu · major · heuristic · Copie d'une lvalue en O(n) → emprunt en O(1)

**Pourquoi** - Un paramètre conteneur par valeur peut recopier tous ses éléments à l'appel. Le scanner cible des paramètres const dont le corps lit uniquement des propriétés scalaires.

**Correction** - Passer le paramètre par référence constante si sa copie indépendante est inutile. Adapter les déclarations, les types de fonction et les appels concernés.

**Quand conserver le code** - Conserver la valeur si la fonction prend possession de l'objet ou a besoin d'un instantané. Une prvalue peut être construite directement dans le paramètre en C++17. Une chaîne courte peut être copiée sans allocation grâce à la SSO. Vérifier les contraintes d'ABI et les interfaces virtuelles.

**Références** - Linters `clang-tidy:performance-unnecessary-value-param` · Autres <https://clang.llvm.org/extra/clang-tidy/checks/performance/unnecessary-value-param.html> <https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#f16-for-in-parameters-pass-cheaply-copied-types-by-value-and-others-by-reference-to-const>

**Cas de référence**

- [cpp/GS117-mesh-size](../../../../../dataset/cases/cpp/GS117-mesh-size)

**cpp**

Avant

```cpp
bool has_entries(const std::vector<Entry> entries) {
    return !entries.empty();
}
```

Après

```cpp
bool has_entries(const std::vector<Entry>& entries) {
    return !entries.empty();
}
```

## GS118

**Copie d'éléments non triviaux dans un range-for**

cpu · major · heuristic · Une copie par élément → une référence par élément

**Pourquoi** - Une variable par valeur construite à partir d'un élément de conteneur recopie celui-ci à chaque tour. Les chaînes et conteneurs possédant de la mémoire peuvent allouer pendant cette copie.

**Correction** - Utiliser const auto& si le corps lit seulement les éléments et n'a pas besoin d'un instantané. Vérifier la durée de vie de l'emprunt et les opérations susceptibles d'invalider la référence.

**Quand conserver le code** - Garder la valeur pour un type trivial ou une copie locale destinée à être modifiée. Les chaînes courtes peuvent éviter l'allocation grâce à la SSO. L'élision des prvalues ne supprime pas en général la copie d'un élément lvalue. Mesurer en release.

**Références** - Linters `clang-tidy:performance-for-range-copy` · Autres <https://clang.llvm.org/extra/clang-tidy/checks/performance/for-range-copy.html>

**Cas de référence**

- [cpp/GS118-label-lengths](../../../../../dataset/cases/cpp/GS118-label-lengths)

**cpp · labels est un std::vector<std::string>**

Avant

```cpp
std::size_t total = 0;
for (auto label : labels) {
    total += label.size();
}
```

Après

```cpp
std::size_t total = 0;
for (const auto& label : labels) {
    total += label.size();
}
```

## GS120

**Copie d'une valeur stable pour un simple emprunt en boucle**

cpu · minor · static · O(n × taille de la valeur) → O(n) pour obtenir la vue

**Pourquoi** - Cloner une String ou copier un vecteur alloue et recopie son contenu avant de l'emprunter. Dans une boucle, la même valeur peut être recopiée à chaque tour.

**Correction** - Obtenir la vue avec as_str() ou as_slice() sur la valeur d'origine. Si la source est déjà une vue, la transmettre directement.

**Quand conserver le code** - Conserver une valeur possédée si elle doit être modifiée, stockée ou transférée. Vérifier les usages qui observent l'adresse du tampon. Le build optimisé peut déjà éliminer une copie dont le contenu ne s'échappe pas.

**Références** - Autres <https://doc.rust-lang.org/std/string/struct.String.html#method.as_str> <https://doc.rust-lang.org/std/vec/struct.Vec.html#method.as_slice>

**Cas de référence**

- [rust/GS120-catalog-template](../../../../../dataset/cases/rust/GS120-catalog-template)

**rust**

Avant

```rust
fn import_labels(template: &String, codes: &[u32]) {
    for code in codes {
        check_label(template.clone().as_str(), *code);
    }
}
```

Après

```rust
fn import_labels(template: &String, codes: &[u32]) {
    for code in codes {
        check_label(template.as_str(), *code);
    }
}
```

## GS121

**Formatage dans une chaîne temporaire avant ajout en boucle**

cpu · minor · static · Même volume formaté, jusqu'à O(n) allocations temporaires évitées

**Pourquoi** - push_str(&format!(…)) construit une chaîne intermédiaire avant de recopier ses octets dans le tampon de sortie. Au fil des éléments, les allocations temporaires s'ajoutent à la croissance du tampon final.

**Correction** - Importer std::fmt::Write et appeler write! sur la String de destination. Conserver la même chaîne de format et traiter le résultat de write!.

**Quand conserver le code** - Garder le tampon intermédiaire si un formateur personnalisé peut échouer et que l'ajout doit rester atomique, ou si le formatage dépend du tampon de destination. Les formats entièrement constants peuvent déjà bénéficier du chemin optimisé de la bibliothèque standard. Mesurer en release.

**Références** - Autres <https://doc.rust-lang.org/std/fmt/trait.Write.html> <https://doc.rust-lang.org/std/macro.write.html>

**Cas de référence**

- [rust/GS121-session-csv](../../../../../dataset/cases/rust/GS121-session-csv)

**rust**

Avant

```rust
fn append_sessions(csv: &mut String, ids: &[u64]) {
    for id in ids {
        csv.push_str(&format!("session,{id}\n"));
    }
}
```

Après

```rust
use std::fmt::Write as _;
fn append_sessions(csv: &mut String, ids: &[u64]) {
    for id in ids {
        write!(csv, "session,{id}\n").unwrap();
    }
}
```

## GS122

**Clone temporaire d'un Arc pour un simple emprunt en boucle**

cpu · minor · static · O(n) incréments et décréments atomiques évités

**Pourquoi** - Arc::clone incrémente le compteur de références fort et la destruction du clone le décrémente. L'accès par as_ref() seul ne prend aucune nouvelle part de propriété.

**Correction** - Appeler as_ref() directement sur l'Arc d'origine tant que la valeur peut être empruntée.

**Quand conserver le code** - Cloner l'Arc si le destinataire doit posséder sa propre référence, par exemple pour une tâche, ou si le programme observe le compteur de références. Le coût unitaire reste faible hors chemin chaud. Le compilateur peut réduire les opérations sur des valeurs qu'il parvient à prouver inobservables, sans garantie pour un compteur partagé.

**Références** - Autres <https://doc.rust-lang.org/std/sync/struct.Arc.html#cloning-references>

**Cas de référence**

- [rust/GS122-calibration-lookup](../../../../../dataset/cases/rust/GS122-calibration-lookup)

**rust**

Avant

```rust
use std::sync::Arc;
fn checksum(cfg: &Arc<Calibration>, inputs: &[u32]) -> u64 {
    let mut total = 0;
    for input in inputs {
        total += read_sample(Arc::clone(&cfg).as_ref(), *input);
    }
    total
}
```

Après

```rust
use std::sync::Arc;
fn checksum(cfg: &Arc<Calibration>, inputs: &[u32]) -> u64 {
    let mut total = 0;
    for input in inputs {
        total += read_sample(cfg.as_ref(), *input);
    }
    total
}
```

## GS123

**Verrouillage en boucle d'un mutex accessible exclusivement**

cpu · minor · static · O(n) prises et libérations du verrou évitées

**Pourquoi** - Un Mutex accessible par référence mutable peut fournir son contenu sans acquérir de verrou. lock() sollicite les primitives de synchronisation à chaque tour alors que l'emprunt garantit déjà l'exclusivité.

**Correction** - Utiliser get_mut() en conservant la gestion de l'empoisonnement. Sortir l'emprunt de la boucle si la sémantique du cas vide le permet.

**Quand conserver le code** - Conserver le verrouillage pour un mutex partagé ou si une opération attend un MutexGuard. get_mut() ne libère pas un verrou déjà abandonné. Mesurer en release, le coût d'un verrou non contendu dépend de la plateforme.

**Références** - Autres <https://doc.rust-lang.org/std/sync/struct.Mutex.html#method.get_mut>

**Cas de référence**

- [rust/GS123-exclusive-tally](../../../../../dataset/cases/rust/GS123-exclusive-tally)

**rust**

Avant

```rust
use std::sync::Mutex;
fn update(tally: &mut Mutex<u64>, samples: &[u64]) {
    for sample in samples {
        *tally.lock().unwrap() += *sample;
    }
}
```

Après

```rust
use std::sync::Mutex;
fn update(tally: &mut Mutex<u64>, samples: &[u64]) {
    for sample in samples {
        *tally.get_mut().unwrap() += *sample;
    }
}
```
