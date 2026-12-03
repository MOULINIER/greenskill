# Catalogue GreenSkill

<!-- Généré par tools/build_kb.py depuis kb/rules/. -->

70 règles · 329 paires d’exemples · 33 dépendances comparées.

Les correspondances indiquent des recouvrements thématiques ou techniques. La liste des détections implémentées est fournie par `greenscan --list-rules`. [État de l’art et sources](research/state-of-the-art.md)

## Couverture

| Référentiel | Règles associées |
|---|---:|
| creedengo | 22/70 |
| RGESN 2024 | 16/70 |
| 115 BP (RWEB) | 31/70 |
| Linters | 27/70 |
| Autres | 11/70 |

| Langage | Paires |
|---|---:|
| c | 4 |
| cpp | 6 |
| csharp | 39 |
| css | 4 |
| dockerfile | 2 |
| go | 29 |
| html | 6 |
| java | 37 |
| javascript | 43 |
| php | 30 |
| python | 42 |
| rust | 31 |
| sql | 14 |
| typescript | 42 |

## Correspondances · creedengo

| Identifiant externe | Règles GreenSkill |
|---|---|
| `GCI1` | [GS501](#gs501) |
| `GCI105` | [GS101](#gs101) |
| `GCI108` | [GS115](#gs115) |
| `GCI109` | [GS108](#gs108) |
| `GCI11` | [GS604](#gs604) |
| `GCI111` | [GS304](#gs304) |
| `GCI12` | [GS604](#gs604) |
| `GCI13` | [GS406](#gs406) |
| `GCI24` | [GS505](#gs505) |
| `GCI29` | [GS610](#gs610) |
| `GCI3` | [GS104](#gs104) |
| `GCI31` | [GS601](#gs601), [GS611](#gs611) |
| `GCI32` | [GS202](#gs202) |
| `GCI36` | [GS603](#gs603) |
| `GCI404` | [GS203](#gs203) |
| `GCI536` | [GS405](#gs405), [GS702](#gs702) |
| `GCI69` | [GS104](#gs104) |
| `GCI72` | [GS501](#gs501) |
| `GCI74` | [GS502](#gs502) |
| `GCI75` | [GS101](#gs101) |
| `GCI77` | [GS103](#gs103) |
| `GCI89` | [GS204](#gs204) |
| `GCI9` | [GS602](#gs602), [GS612](#gs612) |

## Correspondances · RGESN 2024

| Identifiant externe | Règles GreenSkill |
|---|---|
| `3.1` | [GS801](#gs801) |
| `4.1` | [GS603](#gs603), [GS610](#gs610) |
| `4.8` | [GS606](#gs606) |
| `4.9` | [GS607](#gs607) |
| `5.1` | [GS601](#gs601), [GS611](#gs611) |
| `5.2` | [GS601](#gs601), [GS611](#gs611) |
| `5.3` | [GS603](#gs603) |
| `5.4` | [GS603](#gs603) |
| `6.1` | [GS406](#gs406), [GS609](#gs609), [GS611](#gs611) |
| `6.2` | [GS407](#gs407) |
| `6.3` | [GS407](#gs407) |
| `6.4` | [GS601](#gs601) |
| `6.5` | [GS601](#gs601), [GS602](#gs602), [GS609](#gs609), [GS612](#gs612) |
| `6.6` | [GS408](#gs408), [GS704](#gs704) |
| `7.1` | [GS403](#gs403) |
| `7.2` | [GS205](#gs205) |

## Correspondances · 115 BP (RWEB)

| Identifiant externe | Règles GreenSkill |
|---|---|
| `RWEB_0009` | [GS610](#gs610) |
| `RWEB_0014` | [GS607](#gs607) |
| `RWEB_0015` | [GS602](#gs602), [GS612](#gs612) |
| `RWEB_0016` | [GS403](#gs403) |
| `RWEB_0017` | [GS406](#gs406), [GS502](#gs502), [GS503](#gs503), [GS505](#gs505) |
| `RWEB_0021` | [GS401](#gs401), [GS408](#gs408) |
| `RWEB_0023` | [GS205](#gs205) |
| `RWEB_0024` | [GS507](#gs507) |
| `RWEB_0025` | [GS403](#gs403) |
| `RWEB_0032` | [GS606](#gs606), [GS611](#gs611) |
| `RWEB_0035` | [GS612](#gs612) |
| `RWEB_0044` | [GS604](#gs604) |
| `RWEB_0047` | [GS401](#gs401), [GS405](#gs405), [GS702](#gs702) |
| `RWEB_0048` | [GS601](#gs601) |
| `RWEB_0049` | [GS601](#gs601), [GS611](#gs611) |
| `RWEB_0051` | [GS601](#gs601) |
| `RWEB_0052` | [GS604](#gs604), [GS610](#gs610) |
| `RWEB_0053` | [GS612](#gs612) |
| `RWEB_0057` | [GS604](#gs604) |
| `RWEB_0065` | [GS501](#gs501), [GS504](#gs504) |
| `RWEB_0066` | [GS503](#gs503), [GS506](#gs506), [GS508](#gs508), [GS509](#gs509), [GS510](#gs510) |
| `RWEB_0072` | [GS403](#gs403) |
| `RWEB_0074` | [GS407](#gs407) |
| `RWEB_0075` | [GS407](#gs407) |
| `RWEB_0076` | [GS407](#gs407) |
| `RWEB_0077` | [GS802](#gs802) |
| `RWEB_0079` | [GS205](#gs205) |
| `RWEB_0086` | [GS303](#gs303) |
| `RWEB_0087` | [GS304](#gs304), [GS802](#gs802) |
| `RWEB_0099` | [GS603](#gs603) |
| `RWEB_0106` | [GS603](#gs603) |
| `RWEB_0111` | [GS609](#gs609) |

## Correspondances · Linters

| Identifiant externe | Règles GreenSkill |
|---|---|
| `@next/next/no-img-element` | [GS601](#gs601) |
| `@next/next/no-page-custom-font` | [GS606](#gs606) |
| `@next/next/no-sync-scripts` | [GS612](#gs612) |
| `ESLint:no-await-in-loop` | [GS402](#gs402) |
| `Lighthouse:modern-image-formats` | [GS611](#gs611) |
| `Lighthouse:offscreen-images` | [GS601](#gs601) |
| `Lighthouse:third-party-summary` | [GS609](#gs609) |
| `Lighthouse:unused-css-rules` | [GS612](#gs612) |
| `Lighthouse:unused-javascript` | [GS602](#gs602) |
| `Lighthouse:uses-responsive-images` | [GS601](#gs601) |
| `Lighthouse:uses-text-compression` | [GS407](#gs407) |
| `PMD:AvoidInstantiatingObjectsInLoops` | [GS110](#gs110) |
| `PMD:InsufficientStringBufferDeclaration` | [GS202](#gs202) |
| `PMD:UseStringBufferForStringAppends` | [GS101](#gs101) |
| `Roslyn:CA1827` | [GS107](#gs107) |
| `Roslyn:CA1829` | [GS107](#gs107) |
| `Roslyn:CA1848` | [GS304](#gs304) |
| `Roslyn:CA1849` | [GS303](#gs303) |
| `Roslyn:CA1851` | [GS107](#gs107) |
| `Roslyn:CA1869` | [GS110](#gs110) |
| `Roslyn:CA1873` | [GS304](#gs304) |
| `Ruff:C419` | [GS203](#gs203) |
| `Ruff:FURB129` | [GS201](#gs201) |
| `Ruff:FURB192` | [GS106](#gs106) |
| `Ruff:PERF101` | [GS203](#gs203) |
| `Ruff:PERF203` | [GS108](#gs108) |
| `Ruff:PLR6201` | [GS102](#gs102) |
| `Ruff:RUF017` | [GS114](#gs114) |
| `SQLFluff:AM04` | [GS502](#gs502) |
| `Semgrep:python.django.performance.access-foreign-keys` | [GS501](#gs501) |
| `Semgrep:upsell-count` | [GS503](#gs503) |
| `SpotBugs:IIL_PATTERN_COMPILE_IN_LOOP` | [GS103](#gs103) |
| `SpotBugs:SBSC_USE_STRINGBUFFER_CONCATENATION` | [GS101](#gs101) |
| `clang-tidy:performance-avoid-endl` | [GS305](#gs305) |
| `clang-tidy:performance-for-range-copy` | [GS118](#gs118) |
| `clang-tidy:performance-unnecessary-value-param` | [GS117](#gs117) |
| `golangci-lint:prealloc` | [GS202](#gs202) |
| `lodash/import-scope` | [GS602](#gs602) |
| `staticcheck:SA6000` | [GS103](#gs103) |
| `unicorn/prefer-array-find` | [GS203](#gs203) |
| `unicorn/prefer-set-has` | [GS102](#gs102) |

## cpu

### GS101

**Concaténation de chaînes dans une boucle**

cpu · major · static · O(n²) → O(n)

**Pourquoi** - Recopier un préfixe croissant à chaque ajout de fragment de taille fixe touche n(n−1)/2 fragments et crée des chaînes temporaires que le GC finit par traiter.

**Correction** - Accumuler les fragments pour joindre une fois ou utiliser un builder. Écrire directement dans un flux si le résultat peut être consommé progressivement.

**Quand conserver le code** - Conserver le code sur une courte séquence. Les ropes de V8, certaines concaténations uniques CPython et l’ajout PHP `.=` sur une chaîne non partagée peuvent déjà éviter la copie systématique. En Rust, l'ajout via += ou via + avec une String déplacée réutilise son tampon.

**Références** - creedengo `GCI105` `GCI75` · Linters `PMD:UseStringBufferForStringAppends` `SpotBugs:SBSC_USE_STRINGBUFFER_CONCATENATION`

**Cas de référence**

- [cpp/GS101-scene-export](../dataset/cases/cpp/GS101-scene-export)
- [csharp/GS101-rent-receipt-csv](../dataset/cases/csharp/GS101-rent-receipt-csv)
- [go/GS101-gallery-html](../dataset/cases/go/GS101-gallery-html) - N=15000 2,59× · N=55000 2,07×
- [java/GS101-session-csv](../dataset/cases/java/GS101-session-csv)
- [javascript/GS101-catalog-concat](../dataset/cases/javascript/GS101-catalog-concat) - N=40000 1,73× · N=160000 1,46× · N=320000 1,45×
  - Note du harnais - When all fragments already exist, join can be faster even for a length-only consumer. The generated-row preflight case shows a workload where ropes win.
- [javascript/GS101-catalog-indexing](../dataset/cases/javascript/GS101-catalog-indexing)
- [javascript/GS101-catalog-length-preflight](../dataset/cases/javascript/GS101-catalog-length-preflight)
- [php/GS101-exhibit-list-html](../dataset/cases/php/GS101-exhibit-list-html)
- [python/GS101-string-concat](../dataset/cases/python/GS101-string-concat)
- [rust/GS101-catalog-labels](../dataset/cases/rust/GS101-catalog-labels)

Ratio mesuré du temps médian du noyau avant/après, sur paires à checksum égal. [Résultats du harnais](../bench/results/latest.json)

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

### GS102

**Recherche linéaire répétée dans une boucle**

cpu · major · static · O(n·m) → O(n+m) en moyenne

**Pourquoi** - Pour n recherches et m clés, une liste sans correspondance coûte n·m comparaisons. Une table de hachage paie la construction une fois puis une recherche amortie constante.

**Correction** - Construire un set hors boucle avec la même égalité. Parcourir la liste initiale si l’ordre ou les doublons en sortie comptent.

**Quand conserver le code** - Sur quelques éléments, avec une seule recherche ou si les premiers éléments répondent presque toujours, la construction et la mémoire du set peuvent dominer.

**Références** - Linters `Ruff:PLR6201` `unicorn/prefer-set-has`

**Cas de référence**

- [c/GS102-archive-watermarks](../dataset/cases/c/GS102-archive-watermarks)
- [cpp/GS102-visible-meshes](../dataset/cases/cpp/GS102-visible-meshes)
- [csharp/GS102-licensed-surf-spots](../dataset/cases/csharp/GS102-licensed-surf-spots)
- [go/GS102-enrolled-sensors](../dataset/cases/go/GS102-enrolled-sensors)
- [java/GS102-licensed-surf-spots](../dataset/cases/java/GS102-licensed-surf-spots) - N=1000 2,06× · N=12000 83,4× · N=22000 224×
- [javascript/GS102-session-spot-membership](../dataset/cases/javascript/GS102-session-spot-membership)
- [php/GS102-authorized-probes](../dataset/cases/php/GS102-authorized-probes)
- [python/GS102-list-membership](../dataset/cases/python/GS102-list-membership)
- [typescript/GS102-reef-membership](../dataset/cases/typescript/GS102-reef-membership) - N=3000 33,5× · N=6500 42× · N=11000 91,3×

Ratio mesuré du temps médian du noyau avant/après, sur paires à checksum égal. [Résultats du harnais](../bench/results/latest.json)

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

### GS103

**Construction de regex dans une boucle**

cpu · major · static · n constructions → 1

**Pourquoi** - La compilation analyse le motif et alloue les structures de l’automate. Répéter un motif invariant répète ce travail jusqu’à n fois selon le moteur et son cache.

**Correction** - Compiler ou construire une fois hors boucle. Réinitialiser `lastIndex` ou éviter le flag `g`/`y` pour un test indépendant en JS. Réserver un cache borné aux motifs dynamiques récurrents.

**Quand conserver le code** - CPython et PHP mettent des motifs récents en cache. Un motif par entrée, ou un état de matcher propre à chaque entrée, interdit de remonter sans vérifier la sémantique.

**Références** - creedengo `GCI77` · Linters `SpotBugs:IIL_PATTERN_COMPILE_IN_LOOP` `staticcheck:SA6000`

**Cas de référence**

- [cpp/GS103-object-names](../dataset/cases/cpp/GS103-object-names)
- [csharp/GS103-exhibit-code-regex](../dataset/cases/csharp/GS103-exhibit-code-regex)
- [go/GS103-telemetry-frame-regexp](../dataset/cases/go/GS103-telemetry-frame-regexp)
- [java/GS103-exhibit-code-regex](../dataset/cases/java/GS103-exhibit-code-regex)
- [javascript/GS103-sensor-label-regex](../dataset/cases/javascript/GS103-sensor-label-regex)
- [python/GS103-regex-catalogue](../dataset/cases/python/GS103-regex-catalogue)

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

### GS104

**Calcul invariant coûteux dans la condition de boucle**

cpu · major · heuristic · (n+1) évaluations → 1

**Pourquoi** - Une condition de `for` est réévaluée avant chaque tour. Si elle relance un parcours, une requête DOM un `strlen` C ou un `count()` ORM, l’opération entière peut être répétée n+1 fois.

**Correction** - Sortir uniquement le calcul pur qui dépend de données stables. Utiliser une propriété de taille constante quand elle existe et préférer l’itération directe lorsque l’indice est inutile.

**Quand conserver le code** - `strlen` sur une chaîne et `count` sur un tableau PHP sont constants. Conserver une condition dynamique si la chaîne, le DOM ou la collection peut changer. En C et C++, le compilateur peut déjà sortir le calcul de la boucle en mode optimisé si la chaîne est prouvée invariante.

**Références** - creedengo `GCI3` `GCI69`

**Cas de référence**

- [c/GS104-copy-transcript](../dataset/cases/c/GS104-copy-transcript)
- [php/GS104-reading-count](../dataset/cases/php/GS104-reading-count)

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

### GS105

**Jointure par boucles imbriquées**

cpu · major · static · O(n·m) → O(n+m+k) en moyenne

**Pourquoi** - Pour n lignes et m clés de référence, tester chaque paire multiplie le travail. Un index hash évite les paires incompatibles et ne parcourt que les k correspondances produites.

**Correction** - Indexer par clé une fois. Si la clé de droite se répète, indexer par groupe et garder l’ordre du groupe. Les exemples supposent des clés de droite uniques.

**Quand conserver le code** - Petites tables, faible taux de réutilisation, jointure non équi ou table trop grande pour la mémoire. Des données triées permettent aussi une jointure par fusion.

**Cas de référence**

- [go/GS105-exhibit-room-join](../dataset/cases/go/GS105-exhibit-room-join)
- [javascript/GS105-room-exhibit-join](../dataset/cases/javascript/GS105-room-exhibit-join)
- [python/GS105-exhibit-room-join](../dataset/cases/python/GS105-exhibit-room-join)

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

### GS106

**Tri complet pour extraire un extrême**

cpu · major · static · O(n log n) → O(n)

**Pourquoi** - Un tri ordonne toutes les paires nécessaires et peut allouer une copie alors qu’une seule valeur intéresse le consommateur. Un parcours suffit avec au plus n−1 comparaisons.

**Correction** - Utiliser min/max ou une recherche directe. Préserver le comportement sur vide, les égalités, les NaN et les effets de bord. Pour k résultats, envisager un tas borné.

**Quand conserver le code** - Un tri déjà nécessaire pour le rendu ou un index qui fournit le premier résultat a un coût réutilisable. Certains runtimes ont un chemin rapide pour des combinaisons tri/premier.

**Références** - Linters `Ruff:FURB192`

**Cas de référence**

- [csharp/GS106-coolest-sensor-reading](../dataset/cases/csharp/GS106-coolest-sensor-reading) - N=50000 1,36× · N=500000 1,59× · N=2000000 1,58×
  - Note du harnais - The .NET 10 LINQ iterator handles OrderBy(...).First() with a single scan; this comparison does not imply a full sort.
- [javascript/GS106-peak-gust](../dataset/cases/javascript/GS106-peak-gust)
- [python/GS106-sort-for-minimum](../dataset/cases/python/GS106-sort-for-minimum)

Ratio mesuré du temps médian du noyau avant/après, sur paires à checksum égal. [Résultats du harnais](../bench/results/latest.json)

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

### GS107

**Énumérations multiples et matérialisation LINQ/Stream**

cpu · major · static · n éléments → au plus 1 pour l’existence

**Pourquoi** - `Count` sur une source différée peut consommer toute la séquence. `ToList` alloue et copie l’ensemble, et régénérer la séquence peut répéter l’E/S ou une projection coûteuse.

**Correction** - Utiliser `Any`/`anyMatch` pour un test et une propriété `Count` sur une collection. Matérialiser une fois uniquement si un instantané réutilisé est voulu.

**Quand conserver le code** - Conserver une liste si l’appelant a besoin d’indexation ou d’une vue stable. `Count()` sait reconnaître certaines collections de taille connue.

**Références** - Linters `Roslyn:CA1827` `Roslyn:CA1829` `Roslyn:CA1851`

**Cas de référence**

- [csharp/GS107-calibrated-feed](../dataset/cases/csharp/GS107-calibrated-feed)
- [csharp/GS107-telemetry-exists](../dataset/cases/csharp/GS107-telemetry-exists)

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

### GS108

**Exceptions comme contrôle de flux répétitif**

cpu · major · heuristic · Coût proportionnel au taux d’échec

**Pourquoi** - Créer une exception capture souvent une pile, alloue des objets et déroule des cadres. Dix mille valeurs invalides peuvent donc produire dix mille captures de pile.

**Correction** - Préférer une API de conversion sans exception ou reconnaître le format attendu et les bornes avant conversion. Garder la gestion des échecs rares réels.

**Quand conserver le code** - Si la réussite domine, essayer puis gérer l’exception peut être pertinent, en particulier en Python. Une validation redondante peut faire deux parcours ou rejeter des formats valides.

**Références** - creedengo `GCI109` · Linters `Ruff:PERF203`

**Cas de référence**

- [csharp/GS108-sensor-voltage-parse](../dataset/cases/csharp/GS108-sensor-voltage-parse)
- [java/GS108-sensor-voltage-parse](../dataset/cases/java/GS108-sensor-voltage-parse)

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

### GS109

**Boxing en boucle chaude**

cpu · major · heuristic · Jusqu’à n objets enveloppes évitables

**Pourquoi** - Boxer un nombre stocke une valeur primitive dans un objet ou une représentation d’interface. Les objets qui échappent à la boucle ajoutent allocations, indirections et trafic GC.

**Correction** - Conserver un tableau de primitives, une collection générique .NET ou les streams primitifs Java. Convertir seulement à la frontière qui exige des objets.

**Quand conserver le code** - Les petites valeurs peuvent utiliser un cache de wrappers Java. Le compilateur JIT peut éliminer un objet local et certains contrats exigent l’identité, `null` ou des objets.

**Cas de référence**

- [csharp/GS109-boxed-session-durations](../dataset/cases/csharp/GS109-boxed-session-durations)
- [java/GS109-boxed-receipt-total](../dataset/cases/java/GS109-boxed-receipt-total)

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

### GS110

**Objet coûteux instancié dans une boucle**

cpu · major · heuristic · n initialisations → 1

**Pourquoi** - Construire un formateur localisé ou un sérialiseur peut charger des tables, peupler des caches et multiplier les allocations. Avec des réglages stables, n appels refont une partie de l’initialisation.

**Correction** - Réutiliser par configuration stable, avec une durée de vie compatible avec le thread et les mutations. Préférer une fonction stateless ou un objet immutable.

**Quand conserver le code** - Un générateur aléatoire peut porter une graine ou un état propre à l’appel. `SimpleDateFormat` n’est pas thread-safe et un pool d’objets bon marché peut coûter plus cher.

**Références** - Linters `PMD:AvoidInstantiatingObjectsInLoops` `Roslyn:CA1869`

**Cas de référence**

- [csharp/GS110-receipt-json-options](../dataset/cases/csharp/GS110-receipt-json-options)
- [java/GS110-session-date-formatter](../dataset/cases/java/GS110-session-date-formatter)
- [javascript/GS110-swell-number-format](../dataset/cases/javascript/GS110-swell-number-format)
- [python/GS110-decimal-context](../dataset/cases/python/GS110-decimal-context)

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

### GS111

**Récursion sur sous-problèmes répétés**

cpu · major · heuristic · Fibonacci naïf O(φⁿ) → O(n)

**Pourquoi** - Les sous-problèmes identiques forment un graphe mais la récursion naïve reconstruit un arbre d’appels. Fibonacci recalcule chaque branche de taille n−2 et croît exponentiellement.

**Correction** - Mémoriser par état stable ou calculer dans l’ordre des dépendances. Pour Fibonacci, une itération avec deux accumulateurs suffit.

**Quand conserver le code** - Si les sous-problèmes sont disjoints ou modifiés par des effets de bord, un cache ne se justifie pas. Les exemples supposent un entier n positif ou nul. Contrôler le dépassement sur les entiers de taille fixe.

**Cas de référence**

- [python/GS111-route-count](../dataset/cases/python/GS111-route-count) - N=30 186× · N=240 881× · N=450 1,16e+03×
  - Note du harnais - The cached variant clears the map at each benchmark iteration.

Ratio mesuré du temps médian du noyau avant/après, sur paires à checksum égal. [Résultats du harnais](../bench/results/latest.json)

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

### GS113

**Copie profonde répétée d’objets**

cpu · major · heuristic · O(taille du graphe) → O(taille du chemin modifié)

**Pourquoi** - Sérialiser puis relire parcourt deux fois les données et réserve un tampon texte. En boucle, copier tout le graphe multiplie son coût et peut modifier types, valeurs ou identité.

**Correction** - Projeter les champs nécessaires ou copier seulement le chemin modifié si les branches partagées restent immuables. Si le graphe doit être isolé, choisir une primitive de copie adaptée.

**Quand conserver le code** - Un instantané indépendant qui sera muté en profondeur exige une vraie copie. `structuredClone` et la sérialisation JSON couvrent des types différents.

**Cas de référence**

- [javascript/GS113-calibration-copy](../dataset/cases/javascript/GS113-calibration-copy)
- [javascript/GS113-calibration-snapshot](../dataset/cases/javascript/GS113-calibration-snapshot)
- [python/GS113-deepcopy](../dataset/cases/python/GS113-deepcopy)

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

### GS114

**Accumulation par recopie de collection**

cpu · major · static · O(n²) → O(n) amorti

**Pourquoi** - Spread, `concat` et `+` construisent un nouveau tableau. Chaque étape recopie le préfixe, soit environ n²/2 emplacements pour n ajouts unitaires.

**Correction** - Muter un accumulateur local avec `append`/`push` ou produire directement une collection avec `map`/compréhension. Publier l’instantané une fois en sortie.

**Quand conserver le code** - Une mise à jour immutable isolée pour React ou un historique des versions exige de conserver les anciennes valeurs. Pour un historique long, utiliser une structure persistante.

**Références** - Linters `Ruff:RUF017`

**Cas de référence**

- [javascript/GS114-session-duration-list](../dataset/cases/javascript/GS114-session-duration-list)
- [python/GS114-list-copy](../dataset/cases/python/GS114-list-copy)
- [typescript/GS114-session-record](../dataset/cases/typescript/GS114-session-record)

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

### GS115

**Retrait ou insertion répétée en tête de liste**

cpu · major · static · O(n²) → O(n)

**Pourquoi** - Une liste ou un tableau contigu déplace les références après le premier emplacement. Vider par la tête peut déplacer jusqu’à n(n−1)/2 emplacements.

**Correction** - Utiliser `deque`/`ArrayDeque` ou un indice de lecture. Pour une file JS longue, libérer les références consommées et compacter ou utiliser un tampon circulaire.

**Quand conserver le code** - Une file de taille bornée à quelques éléments ou des runtimes avec une optimisation de `shift` peuvent rendre le coût négligeable.

**Références** - creedengo `GCI108`

**Cas de référence**

- [java/GS115-telemetry-queue](../dataset/cases/java/GS115-telemetry-queue)
- [javascript/GS115-gallery-breadth-first](../dataset/cases/javascript/GS115-gallery-breadth-first)
- [python/GS115-list-queue](../dataset/cases/python/GS115-list-queue)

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

### GS117

**Copie d'un conteneur en paramètre de lecture**

cpu · major · heuristic · Copie d'une lvalue en O(n) → emprunt en O(1)

**Pourquoi** - Un paramètre conteneur par valeur peut recopier tous ses éléments à l'appel. Le scanner cible des paramètres const dont le corps lit uniquement des propriétés scalaires.

**Correction** - Passer le paramètre par référence constante si sa copie indépendante est inutile. Adapter les déclarations, les types de fonction et les appels concernés.

**Quand conserver le code** - Conserver la valeur si la fonction prend possession de l'objet ou a besoin d'un instantané. Une prvalue peut être construite directement dans le paramètre en C++17. Une chaîne courte peut être copiée sans allocation grâce à la SSO. Vérifier les contraintes d'ABI et les interfaces virtuelles.

**Références** - Linters `clang-tidy:performance-unnecessary-value-param` · Autres <https://clang.llvm.org/extra/clang-tidy/checks/performance/unnecessary-value-param.html> <https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#f16-for-in-parameters-pass-cheaply-copied-types-by-value-and-others-by-reference-to-const>

**Cas de référence**

- [cpp/GS117-mesh-size](../dataset/cases/cpp/GS117-mesh-size)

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

### GS118

**Copie d'éléments non triviaux dans un range-for**

cpu · major · heuristic · Une copie par élément → une référence par élément

**Pourquoi** - Une variable par valeur construite à partir d'un élément de conteneur recopie celui-ci à chaque tour. Les chaînes et conteneurs possédant de la mémoire peuvent allouer pendant cette copie.

**Correction** - Utiliser const auto& si le corps lit seulement les éléments et n'a pas besoin d'un instantané. Vérifier la durée de vie de l'emprunt et les opérations susceptibles d'invalider la référence.

**Quand conserver le code** - Garder la valeur pour un type trivial ou une copie locale destinée à être modifiée. Les chaînes courtes peuvent éviter l'allocation grâce à la SSO. L'élision des prvalues ne supprime pas en général la copie d'un élément lvalue. Mesurer en release.

**Références** - Linters `clang-tidy:performance-for-range-copy` · Autres <https://clang.llvm.org/extra/clang-tidy/checks/performance/for-range-copy.html>

**Cas de référence**

- [cpp/GS118-label-lengths](../dataset/cases/cpp/GS118-label-lengths)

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

### GS120

**Copie d'une valeur stable pour un simple emprunt en boucle**

cpu · minor · static · O(n × taille de la valeur) → O(n) pour obtenir la vue

**Pourquoi** - Cloner une String ou copier un vecteur alloue et recopie son contenu avant de l'emprunter. Dans une boucle, la même valeur peut être recopiée à chaque tour.

**Correction** - Obtenir la vue avec as_str() ou as_slice() sur la valeur d'origine. Si la source est déjà une vue, la transmettre directement.

**Quand conserver le code** - Conserver une valeur possédée si elle doit être modifiée, stockée ou transférée. Vérifier les usages qui observent l'adresse du tampon. Le build optimisé peut déjà éliminer une copie dont le contenu ne s'échappe pas.

**Références** - Autres <https://doc.rust-lang.org/std/string/struct.String.html#method.as_str> <https://doc.rust-lang.org/std/vec/struct.Vec.html#method.as_slice>

**Cas de référence**

- [rust/GS120-catalog-template](../dataset/cases/rust/GS120-catalog-template)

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

### GS121

**Formatage dans une chaîne temporaire avant ajout en boucle**

cpu · minor · static · Même volume formaté, jusqu'à O(n) allocations temporaires évitées

**Pourquoi** - push_str(&format!(…)) construit une chaîne intermédiaire avant de recopier ses octets dans le tampon de sortie. Au fil des éléments, les allocations temporaires s'ajoutent à la croissance du tampon final.

**Correction** - Importer std::fmt::Write et appeler write! sur la String de destination. Conserver la même chaîne de format et traiter le résultat de write!.

**Quand conserver le code** - Garder le tampon intermédiaire si un formateur personnalisé peut échouer et que l'ajout doit rester atomique, ou si le formatage dépend du tampon de destination. Les formats entièrement constants peuvent déjà bénéficier du chemin optimisé de la bibliothèque standard. Mesurer en release.

**Références** - Autres <https://doc.rust-lang.org/std/fmt/trait.Write.html> <https://doc.rust-lang.org/std/macro.write.html>

**Cas de référence**

- [rust/GS121-session-csv](../dataset/cases/rust/GS121-session-csv)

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

### GS122

**Clone temporaire d'un Arc pour un simple emprunt en boucle**

cpu · minor · static · O(n) incréments et décréments atomiques évités

**Pourquoi** - Arc::clone incrémente le compteur de références fort et la destruction du clone le décrémente. L'accès par as_ref() seul ne prend aucune nouvelle part de propriété.

**Correction** - Appeler as_ref() directement sur l'Arc d'origine tant que la valeur peut être empruntée.

**Quand conserver le code** - Cloner l'Arc si le destinataire doit posséder sa propre référence, par exemple pour une tâche, ou si le programme observe le compteur de références. Le coût unitaire reste faible hors chemin chaud. Le compilateur peut réduire les opérations sur des valeurs qu'il parvient à prouver inobservables, sans garantie pour un compteur partagé.

**Références** - Autres <https://doc.rust-lang.org/std/sync/struct.Arc.html#cloning-references>

**Cas de référence**

- [rust/GS122-calibration-lookup](../dataset/cases/rust/GS122-calibration-lookup)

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

### GS123

**Verrouillage en boucle d'un mutex accessible exclusivement**

cpu · minor · static · O(n) prises et libérations du verrou évitées

**Pourquoi** - Un Mutex accessible par référence mutable peut fournir son contenu sans acquérir de verrou. lock() sollicite les primitives de synchronisation à chaque tour alors que l'emprunt garantit déjà l'exclusivité.

**Correction** - Utiliser get_mut() en conservant la gestion de l'empoisonnement. Sortir l'emprunt de la boucle si la sémantique du cas vide le permet.

**Quand conserver le code** - Conserver le verrouillage pour un mutex partagé ou si une opération attend un MutexGuard. get_mut() ne libère pas un verrou déjà abandonné. Mesurer en release, le coût d'un verrou non contendu dépend de la plateforme.

**Références** - Autres <https://doc.rust-lang.org/std/sync/struct.Mutex.html#method.get_mut>

**Cas de référence**

- [rust/GS123-exclusive-tally](../dataset/cases/rust/GS123-exclusive-tally)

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

## memory

### GS201

**Lecture complète d’un flux volumineux**

memory · major · static · Mémoire O(fichier) → O(tampon + ligne)

**Pourquoi** - Lire puis découper conserve un buffer complet et souvent une copie par ligne. Un fichier de 500 Mo peut donc dépasser le gigaoctet avec le décodage et les objets.

**Correction** - Lire par itérateur, lignes ou blocs bornés et traiter au fil de l’eau. Borner la taille d’un enregistrement et fermer le flux même en cas d’erreur.

**Quand conserver le code** - Un petit fichier borné ou un parseur qui exige l’accès aléatoire peut justifier une lecture intégrale. Conserver le décodage et le traitement des fins de ligne.

**Références** - Linters `Ruff:FURB129`

**Cas de référence**

- [c/GS201-sample-records](../dataset/cases/c/GS201-sample-records)
- [cpp/GS201-scene-records](../dataset/cases/cpp/GS201-scene-records)
- [javascript/GS201-telemetry-file-stream](../dataset/cases/javascript/GS201-telemetry-file-stream)
- [python/GS201-file-stream](../dataset/cases/python/GS201-file-stream)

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

### GS202

**Capacité connue mais collection sous-dimensionnée**

memory · major · heuristic · O(log n) réallocations → 0 avec capacité exacte

**Pourquoi** - Une collection à croissance géométrique réalloue de plus en plus gros et recopie O(n) éléments au total. Lors de la croissance, l’ancien et le nouveau buffer peuvent coexister.

**Correction** - Réserver la taille connue avec `ArrayList(n)`, `List<T>(n)`, `make(..., 0, n)` ou `Vec::with_capacity(n)`. Utiliser une borne raisonnable quand peu d’éléments passent le filtre.

**Quand conserver le code** - Ne pas réserver une estimation non bornée fournie par l’utilisateur. Si le résultat est presque toujours vide ou petit, l’allocation immédiate peut coûter plus cher.

**Références** - creedengo `GCI32` · Linters `PMD:InsufficientStringBufferDeclaration` `golangci-lint:prealloc`

**Cas de référence**

- [cpp/GS202-render-vertices](../dataset/cases/cpp/GS202-render-vertices)
- [csharp/GS202-receivable-list-capacity](../dataset/cases/csharp/GS202-receivable-list-capacity)
- [go/GS202-swell-export-capacity](../dataset/cases/go/GS202-swell-export-capacity)
- [rust/GS202-depth-samples](../dataset/cases/rust/GS202-depth-samples)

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

### GS203

**Matérialisation d’un intermédiaire inutile**

memory · major · static · Mémoire auxiliaire O(n) → O(1)

**Pourquoi** - Construire une liste intermédiaire réserve n emplacements, peut retenir n valeurs et impose un second parcours. Un consommateur qui court-circuite peut souvent s’arrêter bien avant.

**Correction** - Chaîner un itérateur ou fusionner production et consommation. Utiliser `any`/`some` pour une question d’existence avec un prédicat pur.

**Quand conserver le code** - Matérialiser si plusieurs passes, une frontière d’E/S, le tri ou un instantané l’exigent. Un itérateur garde parfois une ressource ouverte plus longtemps.

**Références** - creedengo `GCI404` · Linters `Ruff:C419` `Ruff:PERF101` `unicorn/prefer-array-find`

**Cas de référence**

- [csharp/GS203-materialized-surf-rollup](../dataset/cases/csharp/GS203-materialized-surf-rollup)
- [python/GS203-materialized-sum](../dataset/cases/python/GS203-materialized-sum)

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

### GS204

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

### GS205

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

### GS206

**Tampon agrandi par pas constant dans une boucle**

memory · major · heuristic · O(n) redimensionnements et jusqu'à O(n²) octets copiés → O(log n) redimensionnements et O(n) octets copiés

**Pourquoi** - Demander régulièrement quelques éléments supplémentaires multiplie les appels à l'allocateur. Si le bloc ne peut pas grandir sur place, realloc doit le déplacer et recopier son contenu.

**Correction** - Allouer la taille finale si elle est connue. Sinon maintenir taille et capacité séparément, agrandir géométriquement à saturation, vérifier les débordements et tester le pointeur temporaire avant de remplacer le tampon.

**Quand conserver le code** - Une limite stricte de mémoire peut exclure la capacité excédentaire. Selon l'allocateur et la disposition du tas, une croissance sur place peut éviter les copies. Mesurer la mémoire et le temps en release.

**Références** - Autres <https://www.gnu.org/software/libc/manual/html_node/Changing-Block-Size.html>

**Cas de référence**

- [c/GS206-sample-buffer](../dataset/cases/c/GS206-sample-buffer)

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

## io

### GS301

**Relecture d’un fichier invariant**

io · major · heuristic · n ouvertures et parsings → 1 par version

**Pourquoi** - Même avec le cache de pages OS, reprendre un chemin, ouvrir, lire, décoder et parser implique des syscalls et des allocations. Une configuration lue par requête répète ce coût au débit du service.

**Correction** - Charger un instantané au démarrage ou hors boucle et le passer au consommateur. Prévoir un rechargement atomique par version si le fichier peut changer.

**Quand conserver le code** - Un fichier modifié à chaque requête, des droits dépendant de l’utilisateur ou un outil CLI ponctuel peuvent rendre la relecture nécessaire.

**Cas de référence**

- [c/GS301-survey-calibration](../dataset/cases/c/GS301-survey-calibration)
- [cpp/GS301-camera-calibration](../dataset/cases/cpp/GS301-camera-calibration)
- [php/GS301-probe-calibration-file](../dataset/cases/php/GS301-probe-calibration-file)
- [python/GS301-reopen-config](../dataset/cases/python/GS301-reopen-config)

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

### GS302

**E/S unitaires sans tampon**

io · major · static · n appels → environ n / taille du tampon

**Pourquoi** - Lire ou écrire chaque octet directement multiplie les transitions noyau et les copies. Un tampon de 8 Kio peut agréger jusqu’à 8 192 appels unitaires en un seul.

**Correction** - Utiliser les flux bufferisés ou écrire un bloc complet. Vider explicitement aux frontières de protocole et vérifier les erreurs de flush ou fermeture.

**Quand conserver le code** - Un dialogue interactif ou un accusé de réception doit sortir immédiatement. Vérifier si le flux sous-jacent est déjà bufferisé et distinguer flush et durabilité.

**Cas de référence**

- [csharp/GS302-telemetry-file-buffer](../dataset/cases/csharp/GS302-telemetry-file-buffer)
- [java/GS302-telemetry-file-buffer](../dataset/cases/java/GS302-telemetry-file-buffer)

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

### GS303

**E/S synchrone dans un contexte asynchrone**

io · major · heuristic · Blocage par opération → attente non bloquante ou déportée

**Pourquoi** - Un appel synchrone monopolise le thread de la boucle ou un worker pendant une E/S. En Node, 50 ms de lecture bloquante retardent pendant 50 ms tous les callbacks de la boucle.

**Correction** - Employer une API async et propager l’annulation. Déporter une bibliothèque synchrone dans un pool borné si aucune API async n’existe. Mesurer la saturation et les latences p95.

**Quand conserver le code** - La lecture d’initialisation avant le service est rarement critique. Une opération CPU coûteuse peut toujours bloquer une boucle même derrière une signature async.

**Références** - 115 BP (RWEB) `RWEB_0086` · Linters `Roslyn:CA1849`

**Cas de référence**

- [javascript/GS303-cockpit-file-handler](../dataset/cases/javascript/GS303-cockpit-file-handler)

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

### GS304

**Logs fréquents ou formatés avant filtrage**

io · major · heuristic · n lignes → un résumé ou un échantillon

**Pourquoi** - Une ligne formatée crée des chaînes même si le niveau est filtré. Un niveau actif ajoute verrou, E/S et stockage. À 1 000 lignes/s de 200 octets, la charge brute dépasse 17 Go/jour.

**Correction** - Utiliser le formatage différé ou `LoggerMessage`, garder les calculs coûteux derrière un test du niveau, puis échantillonner ou agréger les événements répétitifs.

**Quand conserver le code** - Les événements d’audit, d’erreur et de sécurité peuvent exiger une ligne individuelle et fiable. Préserver les champs qui servent à corréler et expliquer les incidents.

**Références** - creedengo `GCI111` · 115 BP (RWEB) `RWEB_0087` · Linters `Roslyn:CA1848` `Roslyn:CA1873`

**Cas de référence**

- [javascript/GS304-telemetry-debug-format](../dataset/cases/javascript/GS304-telemetry-debug-format)
- [php/GS304-telemetry-ingest-logs](../dataset/cases/php/GS304-telemetry-ingest-logs)
- [python/GS304-eager-logging](../dataset/cases/python/GS304-eager-logging)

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

### GS305

**Vidage explicite d'un flux après chaque ligne**

io · minor · heuristic · Un flush par ligne → écritures groupées par le tampon

**Pourquoi** - std::endl insère un saut de ligne et vide le tampon. Sur un flux normalement tamponné, l'utiliser par enregistrement peut transformer une écriture groupée en de nombreux petits appels.

**Correction** - Insérer un caractère de fin de ligne et laisser le tampon agir. Vider le flux à la frontière requise, par exemple à la fin de l'export, et conserver la gestion des erreurs.

**Quand conserver le code** - Conserver le flush pour un protocole interactif, une échéance de visibilité par ligne ou un diagnostic qui doit survivre à un arrêt brutal. Un flux déjà non tamponné ne bénéficiera pas du regroupement.

**Références** - Linters `clang-tidy:performance-avoid-endl` · Autres <https://clang.llvm.org/extra/clang-tidy/checks/performance/avoid-endl.html>

**Cas de référence**

- [cpp/GS305-session-export](../dataset/cases/cpp/GS305-session-export)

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

## network

### GS401

**Appels HTTP unitaires dans une boucle**

network · major · heuristic · n requêtes → ⌈n / taille de lot⌉

**Pourquoi** - Chaque requête a des en-têtes, un passage par le serveur et un aller-retour. Pour 100 objets à 20 ms de latence séquentielle, le plancher passe d’environ 2 s à 20 ms avec un seul lot.

**Correction** - Dédupliquer les clés, appeler un endpoint batch par lots bornés, puis réassocier les résultats aux clés en conservant ordre et erreurs individuelles.

**Quand conserver le code** - Un endpoint peut interdire le batch ou imposer une réponse avant la requête suivante. Éviter les lots qui dépassent les limites serveur ou aggravent des retries partiels.

**Références** - 115 BP (RWEB) `RWEB_0021` `RWEB_0047`

**Cas de référence**

- [c/GS401-exhibit-endpoints](../dataset/cases/c/GS401-exhibit-endpoints)
- [cpp/GS401-texture-metadata](../dataset/cases/cpp/GS401-texture-metadata)
- [csharp/GS401-batch-surf-spots](../dataset/cases/csharp/GS401-batch-surf-spots)
- [javascript/GS401-exhibit-batch](../dataset/cases/javascript/GS401-exhibit-batch)
- [php/GS401-swell-forecast-batch](../dataset/cases/php/GS401-swell-forecast-batch)
- [python/GS401-http-batch](../dataset/cases/python/GS401-http-batch)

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

### GS402

**Attentes séquentielles indépendantes**

network · major · heuristic · Latence idéale n·L → ⌈n/k⌉·L à concurrence k

**Pourquoi** - Chaque `await` empêche le départ du suivant. La concurrence réduit le temps d’attente total, mais le nombre d’appels et les octets peuvent rester identiques.

**Correction** - Préférer un batch si disponible. Sinon borner les tâches simultanées, agréger les résultats dans l’ordre requis et gérer annulation, erreurs, délais et limites serveur.

**Quand conserver le code** - Garder le séquentiel quand les opérations se dépendent ou modifient un état partagé. EF Core interdit les opérations parallèles sur le même DbContext.

**Références** - Linters `ESLint:no-await-in-loop`

**Cas de référence**

- [javascript/GS402-swell-concurrency](../dataset/cases/javascript/GS402-swell-concurrency)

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

### GS403

**Appel distant récurrent sans cache**

network · major · llm · Appels amont ≈ requêtes × (1 − taux de hit)

**Pourquoi** - Lire toujours la même version répète transferts, décodage et travail serveur. À 95 % de hits, le nombre d’appels amont tombe à environ un vingtième.

**Correction** - Mettre en cache par ressource, version, paramètres et périmètre d’accès. Borner taille et TTL, coalescer les miss concurrents et invalider sur écriture.

**Quand conserver le code** - Une réponse temps réel ou privée peut exiger une lecture amont à chaque fois. Un ETag valide la fraîcheur avec un aller-retour et supprime seulement le corps si inchangé.

**Références** - RGESN 2024 `7.1` · 115 BP (RWEB) `RWEB_0016` `RWEB_0025` `RWEB_0072`

**Cas de référence**

- [javascript/GS403-alert-profile-ttl](../dataset/cases/javascript/GS403-alert-profile-ttl)
- [php/GS403-beach-weather-ttl](../dataset/cases/php/GS403-beach-weather-ttl)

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

### GS404

**Client HTTP ou pool recréé par appel**

network · major · heuristic · Jusqu’à n handshakes → quelques connexions réutilisées

**Pourquoi** - Un nouveau pool peut rouvrir TCP, TLS et refaire la résolution DNS. À fort débit, sockets en TIME_WAIT et files de connexion augmentent la latence et la mémoire.

**Correction** - Partager un client ou un transport long-vivant, lire ou fermer correctement les réponses et borner les délais. En .NET, utiliser IHttpClientFactory ou PooledConnectionLifetime.

**Quand conserver le code** - Un transport isolé peut être nécessaire pour des certificats ou des proxies différents. Un http.Client Go neuf avec le transport par défaut partage déjà ses connexions.

**Cas de référence**

- [csharp/GS404-reuse-http-client](../dataset/cases/csharp/GS404-reuse-http-client)
- [go/GS404-swell-http-client](../dataset/cases/go/GS404-swell-http-client)
- [python/GS404-http-keepalive](../dataset/cases/python/GS404-http-keepalive)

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

### GS405

**Sondage réseau trop fréquent**

network · major · heuristic · Requêtes périodiques ≈ clients × durée / intervalle

**Pourquoi** - À 1 Hz, un client actif émet 3 600 requêtes par heure même sans changement. Chaque réveil peut activer le CPU du serveur et rallumer ou maintenir la radio mobile.

**Correction** - Employer SSE, webhook ou WebSocket si la source publie ses changements. Sinon suspendre hors usage, espacer avec jitter, utiliser ETag et éviter les requêtes simultanées.

**Quand conserver le code** - Une connexion maintenue est coûteuse ou impossible derrière certains proxies ou appareils. Si les mises à jour sont rares et tolèrent un délai, le polling espacé peut être préférable.

**Références** - creedengo `GCI536` · 115 BP (RWEB) `RWEB_0047`

**Cas de référence**

- [c/GS405-survey-status](../dataset/cases/c/GS405-survey-status)
- [cpp/GS405-render-farm-status](../dataset/cases/cpp/GS405-render-farm-status)
- [javascript/GS405-live-swell-feed](../dataset/cases/javascript/GS405-live-swell-feed)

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

### GS406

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

### GS407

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

### GS408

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

## db

### GS501

**Requêtes SQL ou relations ORM dans une boucle**

db · major · heuristic · 1+n requêtes → 1 ou 2 par page

**Pourquoi** - Une requête charge les parents puis chaque accès ou lookup envoie une requête supplémentaire. Les allers-retours, exécutions et parsings se multiplient même sur une relation indexée.

**Correction** - Charger les relations et projections par page avec un JOIN ou des lots IN. Vérifier le nombre de requêtes et la cardinalité, car joindre plusieurs collections multiplie les lignes.

**Quand conserver le code** - En pagination très petite, des relations rarement accédées peuvent justifier le lazy. Pour plusieurs grandes collections, charger par requêtes séparées et borner les paramètres IN.

**Références** - creedengo `GCI1` `GCI72` · 115 BP (RWEB) `RWEB_0065` · Linters `Semgrep:python.django.performance.access-foreign-keys`

**Cas de référence**

- [c/GS501-archive-sections](../dataset/cases/c/GS501-archive-sections)
- [cpp/GS501-asset-index](../dataset/cases/cpp/GS501-asset-index)
- [csharp/GS501-lease-receipt-join](../dataset/cases/csharp/GS501-lease-receipt-join)
- [javascript/GS501-room-attendance](../dataset/cases/javascript/GS501-room-attendance)
- [php/GS501-exhibit-room-query](../dataset/cases/php/GS501-exhibit-room-query)
- [php/GS501-exhibit-room-template](../dataset/cases/php/GS501-exhibit-room-template)
- [python/GS501-sqlite-n-plus-one](../dataset/cases/python/GS501-sqlite-n-plus-one)
- [typescript/GS501-typed-room-attendance](../dataset/cases/typescript/GS501-typed-room-attendance)

**csharp · EF Core, relation de référence**

Avant

```csharp
foreach (var book in await db.Books.ToListAsync(ct))
    Emit(book.Author.Name);
```

Après

```csharp
var books = await db.Books.Include(b => b.Author).AsNoTracking().ToListAsync(ct);
foreach (var book in books) Emit(book.Author.Name);
```

**go · PostgreSQL, même ensemble de livres et même ordre**

Avant

```go
for _, book := range books {
    var name string
    if err := db.QueryRowContext(ctx, `SELECT name FROM authors WHERE id=$1`, book.AuthorID).Scan(&name); err != nil { return err }
    emit(book.ID, name)
}
```

Après

```go
return streamBookAuthors(ctx, db, `
    SELECT b.id, a.name FROM books b JOIN authors a ON a.id=b.author_id
    ORDER BY b.id`)
```

**java · Spring Data JPA, relation to-one**

Avant

```java
List<Book> findByPublishedTrue();
// Le service lit book.getAuthor().getName() pour chaque livre.
```

Après

```java
@EntityGraph(attributePaths = "author")
List<Book> findByPublishedTrue();
```

**javascript · Prisma**

Avant

```javascript
const books = await prisma.book.findMany();
for (const book of books) emit(await prisma.author.findUnique({ where: { id: book.authorId } }));
```

Après

```javascript
const books = await prisma.book.findMany({ include: { author: true } });
for (const book of books) emit(book.author);
```

**php · Doctrine, fetch join par sélection de l’alias**

Avant

```php
$books = $em->createQuery('SELECT b FROM App\Entity\Book b')->getResult();
foreach ($books as $book) emit($book->getAuthor()->getName());
```

Après

```php
$dql = 'SELECT b, a FROM App\Entity\Book b LEFT JOIN b.author a';
foreach ($em->createQuery($dql)->getResult() as $book) emit($book->getAuthor()->getName());
```

**php · Laravel Eloquent**

Avant

```php
foreach (Book::all() as $book) emit($book->author->name);
```

Après

```php
foreach (Book::with('author')->get() as $book) emit($book->author->name);
```

**python · Django, FK / OneToOne**

Avant

```python
for book in Book.objects.all():
    emit(book.author.name)
```

Après

```python
for book in Book.objects.select_related('author'):
    emit(book.author.name)
```

**python · Django, collection inverse**

Avant

```python
for author in Author.objects.all():
    emit(list(author.books.all()))
```

Après

```python
for author in Author.objects.prefetch_related('books'):
    emit(list(author.books.all()))
```

**python · SQLAlchemy**

Avant

```python
for author in session.scalars(select(Author)):
    emit(author.books)
```

Après

```python
query = select(Author).options(selectinload(Author.books))
for author in session.scalars(query):
    emit(author.books)
```

**rust · SQLx, même ensemble de livres**

Avant

```rust
for book in books { emit(author_name(pool, book.author_id).await?); }
```

Après

```rust
let names = sqlx::query_scalar::<_, String>(
    "SELECT a.name FROM books b JOIN authors a ON a.id=b.author_id ORDER BY b.id"
).fetch_all(pool).await?;
for name in names { emit(name); }
```

**sql · FK non nullable, parents existants**

Avant

```sql
SELECT id, author_id FROM books;
-- Application, une requête par livre
SELECT name FROM authors WHERE id = :author_id;
```

Après

```sql
SELECT b.id, a.name FROM books b JOIN authors a ON a.id = b.author_id;
```

**typescript · Prisma, FK non nullable**

Avant

```typescript
const books = await prisma.book.findMany();
for (const book of books) emit(await prisma.author.findUnique({ where: { id: book.authorId } }));
```

Après

```typescript
const books = await prisma.book.findMany({ include: { author: true } });
for (const { author } of books) emit(author);
```

### GS502

**Projection SQL trop large**

db · major · static · Gain proportionnel aux colonnes écartées

**Pourquoi** - `SELECT *` force le serveur à lire et encoder les champs inutiles, augmente les copies client et peut exclure un plan couvert par un index. Une colonne BLOB peut dominer le coût.

**Correction** - Lister les colonnes attendues avec alias explicites. Garder la projection cohérente avec le décodeur et le contrat du client.

**Quand conserver le code** - `COUNT(*)` ne lit pas toutes les colonnes et `EXISTS (SELECT *)` ignore en général la projection. Une exportation complète peut exiger tous les champs.

**Références** - creedengo `GCI74` · 115 BP (RWEB) `RWEB_0017` · Linters `SQLFluff:AM04`

**Cas de référence**

- [php/GS502-spot-profile-projection](../dataset/cases/php/GS502-spot-profile-projection)
- [sql/GS502-exhibit-projection](../dataset/cases/sql/GS502-exhibit-projection)

**csharp · ADO.NET, adapter la lecture des colonnes**

Avant

```csharp
command.CommandText = "SELECT * FROM books";
```

Après

```csharp
command.CommandText = "SELECT id, title FROM books";
```

**go · database/sql**

Avant

```go
rows, err := db.QueryContext(ctx, `SELECT * FROM books`)
```

Après

```go
rows, err := db.QueryContext(ctx, `SELECT id, title FROM books`)
```

**java · JDBC**

Avant

```java
var rows = statement.executeQuery("SELECT * FROM books");
```

Après

```java
var rows = statement.executeQuery("SELECT id, title FROM books");
```

**javascript · node-postgres**

Avant

```javascript
const { rows } = await pool.query('SELECT * FROM books');
```

Après

```javascript
const { rows } = await pool.query('SELECT id, title FROM books');
```

**php · PDO**

Avant

```php
$rows = $pdo->query('SELECT * FROM books');
```

Après

```php
$rows = $pdo->query('SELECT id, title FROM books');
```

**python · sqlite3, le consommateur ne lit que id et title**

Avant

```python
rows = connection.execute('SELECT * FROM books').fetchall()
```

Après

```python
rows = connection.execute('SELECT id, title FROM books').fetchall()
```

**rust · SQLx**

Avant

```rust
let books = sqlx::query_as::<_, Book>("SELECT * FROM books").fetch_all(pool).await?;
```

Après

```rust
let books = sqlx::query_as::<_, BookSummary>("SELECT id, title FROM books").fetch_all(pool).await?;
```

**sql**

Avant

```sql
SELECT * FROM books WHERE published;
```

Après

```sql
SELECT id, title FROM books WHERE published;
```

**typescript · node-postgres**

Avant

```typescript
const { rows } = await pool.query<Book>('SELECT * FROM books');
```

Après

```typescript
const { rows } = await pool.query<Pick<Book, 'id' | 'title'>>('SELECT id, title FROM books');
```

### GS503

**Filtre ou agrégat déplacé vers l’application**

db · major · heuristic · Un agrégat fait passer le transfert de n lignes à une seule

**Pourquoi** - Matérialiser les lignes pour compter ou filtrer impose réseau, décodage et allocations avant de jeter la plupart des données. Le SGBD peut exploiter index et agrégations natives.

**Correction** - Appliquer `Where`, `Count`, `Exists` ou `GROUP BY` avant la matérialisation. Vérifier le SQL émis, la sémantique de NULL, le fuseau et la collation.

**Quand conserver le code** - Conserver le calcul client si le prédicat est impossible à traduire ou si la collection est déjà nécessaire en mémoire. Réduire alors le transfert avec un préfiltre équivalent.

**Références** - 115 BP (RWEB) `RWEB_0017` `RWEB_0066` · Linters `Semgrep:upsell-count`

**Cas de référence**

- [php/GS503-published-exhibit-count](../dataset/cases/php/GS503-published-exhibit-count)
- [python/GS503-sqlite-aggregation](../dataset/cases/python/GS503-sqlite-aggregation)

**csharp · EF Core**

Avant

```csharp
var count = (await db.Books.ToListAsync(ct)).Count(b => b.Published);
```

Après

```csharp
var count = await db.Books.CountAsync(b => b.Published, ct);
```

**go**

Avant

```go
books, err := loadBooks(ctx, db)
if err != nil { return err }
var count int64
for _, book := range books { if book.Published { count++ } }
```

Après

```go
var count int64
err := db.QueryRowContext(ctx, `SELECT COUNT(*) FROM books WHERE published`).Scan(&count)
if err != nil { return err }
```

**java · Spring Data JPA, déclarer la méthode dérivée**

Avant

```java
long count = repository.findAll().stream().filter(Book::isPublished).count();
```

Après

```java
long count = repository.countByPublishedTrue();
```

**javascript · Prisma**

Avant

```javascript
const count = (await prisma.book.findMany()).filter(b => b.published).length;
```

Après

```javascript
const count = await prisma.book.count({ where: { published: true } });
```

**php · Laravel Eloquent**

Avant

```php
$count = Book::all()->where('published', true)->count();
```

Après

```php
$count = Book::query()->where('published', true)->count();
```

**python · Django**

Avant

```python
count = len([b for b in Book.objects.all() if b.published])
```

Après

```python
count = Book.objects.filter(published=True).count()
```

**rust · SQLx**

Avant

```rust
let count = load_books(pool).await?.iter().filter(|book| book.published).count() as i64;
```

Après

```rust
let count = sqlx::query_scalar::<_, i64>("SELECT COUNT(*) FROM books WHERE published")
    .fetch_one(pool).await?;
```

**sql**

Avant

```sql
SELECT id, published FROM books;
-- L’application compte les lignes publiées.
```

Après

```sql
SELECT count(*) FROM books WHERE published;
```

**typescript · Prisma**

Avant

```typescript
const books: Book[] = await prisma.book.findMany();
const count = books.filter(b => b.published).length;
```

Après

```typescript
const count = await prisma.book.count({ where: { published: true } });
```

### GS504

**Insertions unitaires sans lot ni transaction**

db · major · heuristic · n commits → 1 par lot

**Pourquoi** - En autocommit, chaque INSERT peut déclencher son aller-retour et sa synchronisation du journal. Un lot de 100 réduit jusqu’à 100 validations séparées à une validation.

**Correction** - Utiliser batch du driver, insert multi-valeurs, COPY ou BulkCopy selon le moteur. Borner le lot par paramètres et bytes, puis définir l’atomicité et le traitement des erreurs.

**Quand conserver le code** - Une transaction géante allonge les verrous et le journal. Préserver les événements, valeurs par défaut et identifiants générés si le chemin bulk les traite différemment.

**Références** - 115 BP (RWEB) `RWEB_0065`

**Cas de référence**

- [csharp/GS504-batch-receipt-inserts](../dataset/cases/csharp/GS504-batch-receipt-inserts)
- [javascript/GS504-telemetry-transaction](../dataset/cases/javascript/GS504-telemetry-transaction)
- [php/GS504-telemetry-ingest-transaction](../dataset/cases/php/GS504-telemetry-ingest-transaction)
- [python/GS504-sqlite-batch-insert](../dataset/cases/python/GS504-sqlite-batch-insert)

**csharp · EF Core, contexte d’import dédié**

Avant

```csharp
foreach (var label in labels) {
    db.Labels.Add(label);
    await db.SaveChangesAsync(ct);
}
```

Après

```csharp
foreach (var chunk in labels.Chunk(100)) {
    db.Labels.AddRange(chunk);
    await db.SaveChangesAsync(ct);
    db.ChangeTracker.Clear();
}
```

**go · pgx, lot borné**

Avant

```go
for _, row := range rows {
    if _, err := pool.Exec(ctx, `INSERT INTO labels(name) VALUES($1)`, row[0]); err != nil { return err }
}
```

Après

```go
_, err := pool.CopyFrom(ctx, pgx.Identifier{"labels"}, []string{"name"}, pgx.CopyFromRows(rows))
if err != nil { return err }
```

**java · JDBC, connexion dédiée initialement en autocommit et lot borné**

Avant

```java
for (String name : names) {
    stmt.setString(1, name);
    stmt.executeUpdate();
}
```

Après

```java
conn.setAutoCommit(false);
try {
    for (String name : names) { stmt.setString(1, name); stmt.addBatch(); }
    stmt.executeBatch();
    conn.commit();
} catch (SQLException failure) { conn.rollback(); throw failure; }
finally { conn.setAutoCommit(true); }
```

**javascript · Prisma, si retours unitaires inutiles**

Avant

```javascript
for (const row of rows) await prisma.label.create({ data: row });
```

Après

```javascript
for (let i = 0; i < rows.length; i += 100) {
  await prisma.label.createMany({ data: rows.slice(i, i + 100) });
}
```

**php · Laravel Query Builder**

Avant

```php
foreach ($rows as $row) DB::table('labels')->insert($row);
```

Après

```php
foreach (array_chunk($rows, 100) as $batch) DB::table('labels')->insert($batch);
```

**python · sqlite3, transaction activée**

Avant

```python
for row in rows:
    with connection:
        connection.execute('INSERT INTO labels(name) VALUES (?)', row)
```

Après

```python
with connection:
    connection.executemany('INSERT INTO labels(name) VALUES (?)', rows)
```

**rust · SQLx et PostgreSQL**

Avant

```rust
for name in names {
    sqlx::query("INSERT INTO labels(name) VALUES ($1)").bind(name).execute(pool).await?;
}
```

Après

```rust
sqlx::query("INSERT INTO labels(name) SELECT unnest($1::text[])")
    .bind(&names).execute(pool).await?;
```

**sql**

Avant

```sql
INSERT INTO labels (name) VALUES ('A');
INSERT INTO labels (name) VALUES ('B');
```

Après

```sql
INSERT INTO labels (name) VALUES ('A'), ('B');
```

**typescript · Prisma, entrées typées CreateManyInput**

Avant

```typescript
for (const row of rows) await prisma.label.create({ data: row });
```

Après

```typescript
for (let i = 0; i < rows.length; i += 100) {
  await prisma.label.createMany({ data: rows.slice(i, i + 100) });
}
```

### GS505

**Liste de résultats sans limite**

db · major · heuristic · Lignes en mémoire O(total) → O(taille de page)

**Pourquoi** - Une liste non bornée expose coût et mémoire à la taille de table. Un OFFSET profond peut toujours faire parcourir les N lignes précédentes même si la page ne contient que 50 objets.

**Correction** - Borner la taille de page, imposer un ordre unique et retourner un curseur. Indexer l’ordre de pagination, par exemple `(date, id)` pour départager les égalités.

**Quand conserver le code** - Un export complet peut utiliser un curseur serveur ou un flux en tâche dédiée. Définir les garanties quand les données changent durant la pagination.

**Références** - creedengo `GCI24` · 115 BP (RWEB) `RWEB_0017`

**Cas de référence**

- [php/GS505-exhibit-catalog-pages](../dataset/cases/php/GS505-exhibit-catalog-pages)
- [sql/GS505-session-pagination](../dataset/cases/sql/GS505-session-pagination)

**csharp · EF Core**

Avant

```csharp
return await db.Books.OrderBy(b => b.Id).ToListAsync(ct);
```

Après

```csharp
return await db.Books.Where(b => b.Id > afterId)
    .OrderBy(b => b.Id).Take(50).ToListAsync(ct);
```

**go · PostgreSQL**

Avant

```go
rows, err := db.QueryContext(ctx, `SELECT id, title FROM books ORDER BY id`)
```

Après

```go
rows, err := db.QueryContext(ctx, `SELECT id, title FROM books WHERE id > $1 ORDER BY id LIMIT 50`, afterID)
```

**java · Spring Data JPA**

Avant

```java
List<Book> findAllByOrderByIdAsc();
```

Après

```java
List<Book> findTop50ByIdGreaterThanOrderByIdAsc(long afterId);
```

**javascript · Prisma**

Avant

```javascript
const books = await prisma.book.findMany({ orderBy: { id: 'asc' } });
```

Après

```javascript
const books = await prisma.book.findMany({
  where: { id: { gt: afterId } }, orderBy: { id: 'asc' }, take: 50
});
```

**php · Laravel Eloquent**

Avant

```php
return Book::orderBy('id')->get();
```

Après

```php
return Book::orderBy('id')->cursorPaginate(50);
```

**python · Django**

Avant

```python
books = list(Book.objects.order_by('id'))
```

Après

```python
books = list(Book.objects.filter(id__gt=after_id).order_by('id')[:50])
```

**rust · SQLx et PostgreSQL**

Avant

```rust
let rows = sqlx::query("SELECT id, title FROM books ORDER BY id").fetch_all(pool).await?;
```

Après

```rust
let rows = sqlx::query("SELECT id, title FROM books WHERE id > $1 ORDER BY id LIMIT 50")
    .bind(after_id).fetch_all(pool).await?;
```

**sql**

Avant

```sql
SELECT id, title FROM books ORDER BY id;
```

Après

```sql
SELECT id, title FROM books WHERE id > :after_id ORDER BY id LIMIT 50;
```

**typescript · Prisma**

Avant

```typescript
const list = () => prisma.book.findMany({ orderBy: { id: 'asc' } });
```

Après

```typescript
const list = (afterId: number) => prisma.book.findMany({
  where: { id: { gt: afterId } }, orderBy: { id: 'asc' }, take: 50
});
```

### GS506

**Prédicat non exploitable par un index ordinaire**

db · major · heuristic · Scan O(n) → recherche O(log n + résultats) si sélective

**Pourquoi** - Une fonction sur la colonne ou un motif avec joker initial empêche souvent une recherche directe par B-tree. Sur une table volumineuse, le moteur recalcule et examine chaque ligne.

**Correction** - Réécrire une date en plage semi-ouverte sur la colonne brute, ou utiliser un index d’expression ou trigramme adapté. Comparer les plans réels avec les paramètres de production.

**Quand conserver le code** - Une table petite ou une condition peu sélective justifie un scan. Une recherche de sous-chaîne exige la même sémantique après correction et ne devient pas une recherche de préfixe.

**Références** - 115 BP (RWEB) `RWEB_0066`

**Cas de référence**

- [sql/GS506-accession-suffix](../dataset/cases/sql/GS506-accession-suffix)
- [sql/GS506-indexed-year-range](../dataset/cases/sql/GS506-indexed-year-range)

**sql · PostgreSQL, mesurer la sélectivité**

Avant

```sql
SELECT id FROM books WHERE title LIKE '%mer%';
```

Après

```sql
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX books_title_trgm ON books USING gin (title gin_trgm_ops);
SELECT id FROM books WHERE title LIKE '%mer%';
```

**sql · start_at de type timestamp sans fuseau**

Avant

```sql
SELECT id FROM events WHERE CAST(start_at AS date) = DATE '2026-12-03';
```

Après

```sql
SELECT id FROM events
WHERE start_at >= TIMESTAMP '2026-12-03 00:00:00'
  AND start_at <  TIMESTAMP '2026-12-04 00:00:00';
```

### GS507

**Connexion à la base sans réutilisation**

db · major · heuristic · Jusqu’à n connexions physiques → quelques connexions durables

**Pourquoi** - Une connexion physique initie TCP, parfois TLS puis authentification et état de session. Les ouvertures répétées consomment des files, des sockets et des ressources SGBD.

**Correction** - Créer un pool borné au démarrage par périmètre de connexion et emprunter pour la durée de la transaction. Fermer le handle logique, remettre l’état de session à zéro et borner l’attente.

**Quand conserver le code** - ADO.NET et certains pilotes mutualisent déjà les connexions par chaîne. L’ouverture et la fermeture logique par requête sont alors souhaitables. SQLite local a d’autres coûts et règles de concurrence.

**Références** - 115 BP (RWEB) `RWEB_0024`

**Cas de référence**

- [php/GS507-probe-status-connection](../dataset/cases/php/GS507-probe-status-connection)
- [python/GS507-sqlite-connection](../dataset/cases/python/GS507-sqlite-connection)

**csharp · SqlClient, pooling par défaut et chaîne stable**

Avant

```csharp
await using var conn = new SqlConnection(dsn + ";Pooling=false");
await conn.OpenAsync(ct);
return await ReadAsync(conn, ct);
```

Après

```csharp
await using var conn = new SqlConnection(dsn);
await conn.OpenAsync(ct);
return await ReadAsync(conn, ct);
```

**go · database/sql, *sql.DB est un pool**

Avant

```go
db, err := sql.Open(driver, dsn)
if err != nil { return err }
defer db.Close()
return read(ctx, db)
```

Après

```go
return read(ctx, sharedDB)
```

**java · JDBC, DataSource HikariCP partagé**

Avant

```java
try (var conn = DriverManager.getConnection(url, user, password)) { return read(conn); }
```

Après

```java
try (var conn = dataSource.getConnection()) { return read(conn); }
```

**javascript · node-postgres, pool partagé et requête unitaire**

Avant

```javascript
const client = new Client(config);
await client.connect();
try { return await client.query(sql); }
finally { await client.end(); }
```

Après

```javascript
return pool.query(sql);
```

**php · PDO, réutilisation dans le traitement courant**

Avant

```php
foreach ($ids as $id) emit(readBook(new PDO($dsn, $user, $password), $id));
```

Après

```php
$db = new PDO($dsn, $user, $password);
foreach ($ids as $id) emit(readBook($db, $id));
```

**python · psycopg_pool, pool créé au démarrage**

Avant

```python
with closing(psycopg.connect(dsn)) as conn:
    return query(conn)
```

Après

```python
with pool.connection() as conn:
    return query(conn)
```

**rust · SQLx, PgPool partagé**

Avant

```rust
let conn = PgConnection::connect(dsn).await?;
return read(conn).await;
```

Après

```rust
let conn = pool.acquire().await?;
return read(conn).await;
```

**typescript · node-postgres**

Avant

```typescript
const client = new Client(config);
await client.connect();
try { return await client.query<Book>(sql); }
finally { await client.end(); }
```

Après

```typescript
return pool.query<Book>(sql);
```

### GS508

**Tri aléatoire complet ou comptage pour tester l’existence**

db · major · heuristic · Un test d’existence passe de n correspondances à au plus une

**Pourquoi** - `ORDER BY RAND()` attribue une valeur aléatoire à chaque candidat et inspecte tous les candidats, même si le moteur utilise un tri top-N. `COUNT(*)` parcourt toutes les correspondances logiques pour donner leur nombre.

**Correction** - Utiliser EXISTS pour un booléen. Pour la sélection aléatoire, préciser si l’uniformité et la taille sont requises, puis choisir un échantillonnage adapté ou un index auxiliaire.

**Quand conserver le code** - Un échantillon de pages peut être déséquilibré et vide. Un `ORDER BY RANDOM()` sur un petit ensemble filtré peut rester le bon choix pour tirer uniformément.

**Références** - 115 BP (RWEB) `RWEB_0066`

**Cas de référence**

- [sql/GS508-kiosk-draw-and-existence](../dataset/cases/sql/GS508-kiosk-draw-and-existence)

**sql**

Avant

```sql
SELECT COUNT(*) > 0 FROM labels WHERE active;
```

Après

```sql
SELECT EXISTS (SELECT 1 FROM labels WHERE active);
```

**sql · PostgreSQL, uniquement si échantillon approximatif et taille variable acceptés**

Avant

```sql
SELECT id FROM labels ORDER BY random() LIMIT 20;
```

Après

```sql
SELECT id FROM labels TABLESAMPLE SYSTEM (1) LIMIT 20;
```

### GS509

**Index absent sur une requête fréquente**

db · major · heuristic · Recherche sélective O(n) → O(log n + k)

**Pourquoi** - Sans index utilisable, un filtre peut parcourir toute la table et un tri demande mémoire ou disque. L’index accélère la lecture sélective mais augmente le volume disque et le coût de chaque écriture.

**Correction** - Vérifier le plan réel et la sélectivité. Indexer dans l’ordre des colonnes d’égalité puis plage ou tri, en tenant compte des index existants et du coût de migration.

**Quand conserver le code** - Une petite table, un filtre non sélectif ou des écritures dominantes favorisent parfois le scan. Le schéma analysé peut omettre les index du déploiement.

**Références** - 115 BP (RWEB) `RWEB_0066`

**Cas de référence**

- [sql/GS509-telemetry-indexes](../dataset/cases/sql/GS509-telemetry-indexes)

**sql · Vérifier avec EXPLAIN et prévoir la stratégie de création en production**

Avant

```sql
SELECT id, start_at FROM events
WHERE venue_id = 42 ORDER BY start_at LIMIT 50;
```

Après

```sql
CREATE INDEX events_venue_start_idx ON events (venue_id, start_at);
SELECT id, start_at FROM events
WHERE venue_id = 42 ORDER BY start_at LIMIT 50;
```

### GS510

**Traitement SQL ligne par ligne**

db · major · heuristic · n recherches et écritures → une opération ensembliste

**Pourquoi** - Le curseur répète interprétation et accès pour chaque ligne. Une UDF scalaire peut empêcher une optimisation globale, rendre le prédicat opaque et bloquer la parallélisation si elle n’est pas inlinée.

**Correction** - Écrire `UPDATE` avec JOIN, `INSERT SELECT` ou une agrégation. Dédupliquer la source par clé, conserver la logique d’erreurs et vérifier le plan avec et sans inlining.

**Quand conserver le code** - Certaines actions ont un ordre ou un effet externe par ligne. Traiter alors par lots et documenter les verrous et reprises. Un moteur peut déjà inliner une UDF simple.

**Références** - 115 BP (RWEB) `RWEB_0066`

**Cas de référence**

- [sql/GS510-archive-badges](../dataset/cases/sql/GS510-archive-badges)

**sql · SQL Server, @day de type date et DayOfLog sans conversion de fuseau**

Avant

```sql
SELECT id FROM logs WHERE dbo.DayOfLog(created_at) = @day;
```

Après

```sql
SELECT id FROM logs
WHERE created_at >= @day AND created_at < DATEADD(day, 1, @day);
```

**sql · SQL Server, mêmes effets en l’absence de triggers par instruction dépendants du lot**

Avant

```sql
DECLARE c CURSOR LOCAL FAST_FORWARD FOR SELECT id FROM labels WHERE expired = 1;
OPEN c;
DECLARE @id int;
FETCH NEXT FROM c INTO @id;
WHILE @@FETCH_STATUS = 0
BEGIN
    UPDATE labels SET active = 0 WHERE id = @id;
    FETCH NEXT FROM c INTO @id;
END;
CLOSE c;
DEALLOCATE c;
```

Après

```sql
UPDATE labels SET active = 0 WHERE expired = 1;
```

### GS511

**Chargement et suivi ORM disproportionnés**

db · major · heuristic · Jusqu’à p × a × b lignes pour deux collections jointes

**Pourquoi** - La lecture suivie alloue des entrées de suivi et parfois des snapshots. Les deux collections sœurs de tailles a et b d’un parent peuvent multiplier les lignes jointes, chaque ligne répétant les champs du parent.

**Correction** - Projeter les champs lus et filtrer avant matérialisation. En EF, utiliser AsNoTracking pour les entités en lecture et AsSplitQuery pour plusieurs collections. Revoir la cohérence entre requêtes et le coût des allers-retours.

**Quand conserver le code** - Conserver le suivi pour écriture et résolution d’identité si nécessaire. Sur un petit graphe, un JOIN unique peut être plus rapide. L’utilisation d’une transaction peut être nécessaire pour un instantané cohérent.

**Cas de référence**

- [csharp/GS511-filter-outstanding-receipts](../dataset/cases/csharp/GS511-filter-outstanding-receipts)
- [csharp/GS511-lease-receipt-navigation](../dataset/cases/csharp/GS511-lease-receipt-navigation)
- [csharp/GS511-readonly-receipt-tracking](../dataset/cases/csharp/GS511-readonly-receipt-tracking)
- [php/GS511-surf-session-spots](../dataset/cases/php/GS511-surf-session-spots)

**csharp · EF Core, deux collections et lecture seule**

Avant

```csharp
return await db.Blogs.Include(b => b.Posts).Include(b => b.Contributors).ToListAsync(ct);
```

Après

```csharp
return await db.Blogs.AsNoTracking().AsSplitQuery()
    .Include(b => b.Posts).Include(b => b.Contributors).ToListAsync(ct);
```

**csharp · EF Core, projection DTO sans entité**

Avant

```csharp
var books = await db.Books.Include(b => b.Author).ToListAsync(ct);
return books.Where(b => b.Published)
    .Select(b => new BookSummary(b.Id, b.Title, b.Author.Name)).ToList();
```

Après

```csharp
return await db.Books.Where(b => b.Published)
    .Select(b => new BookSummary(b.Id, b.Title, b.Author.Name))
    .ToListAsync(ct);
```

**java · Spring Data JPA, projection DTO avec BookSummary défini comme record**

Avant

```java
return repository.findAll().stream().filter(Book::isPublished)
    .map(b -> new BookSummary(b.getId(), b.getTitle())).toList();
```

Après

```java
return repository.findByPublishedTrue();
// Déclaration dans le repository
// List<BookSummary> findByPublishedTrue();
```

**php · Doctrine ORM, projection scalaire**

Avant

```php
$books = $em->getRepository(Book::class)->findAll();
return array_map(fn ($b) => $b->getTitle(), $books);
```

Après

```php
return $em->createQuery('SELECT b.title FROM App\Entity\Book b')->getSingleColumnResult();
```

**php · Laravel Eloquent**

Avant

```php
return Book::all()->filter(fn ($b) => $b->published)->pluck('title');
```

Après

```php
return Book::query()->where('published', true)->pluck('title');
```

**python · Django, projection avant matérialisation**

Avant

```python
return [b.title for b in Book.objects.all() if b.published]
```

Après

```python
return list(Book.objects.filter(published=True).values_list('title', flat=True))
```

**python · SQLAlchemy, projection scalaire**

Avant

```python
return [b.title for b in session.scalars(select(Book)) if b.published]
```

Après

```python
return list(session.scalars(select(Book.title).where(Book.published.is_(True))))
```

## frontend

### GS601

**Images web non adaptées à l’affichage**

frontend · major · heuristic · Rapport de pixels = (largeur source / largeur cible)² à ratio constant

**Pourquoi** - Un carré de 4 000 px décodé pour 400 px contient 100 fois plus de pixels et peut réserver environ 64 Mo en RGBA. Une image hors écran chargée tôt concurrence les ressources visibles.

**Correction** - Fournir tailles, `srcset` et `sizes`, utiliser un format compressé adapté et différer les images hors écran. Réserver la taille avec `width` et `height`.

**Quand conserver le code** - L’image principale au-dessus de la ligne de flottaison doit généralement partir tôt. Les logos SVG, illustrations avec transparence et détails photo ont des contraintes distinctes.

**Références** - creedengo `GCI31` · RGESN 2024 `5.1` `5.2` `6.4` `6.5` · 115 BP (RWEB) `RWEB_0048` `RWEB_0049` `RWEB_0051` · Linters `@next/next/no-img-element` `Lighthouse:offscreen-images` `Lighthouse:uses-responsive-images` · Autres <https://developers.google.com/speed/webp>

**Cas de référence**

- [html/GS601-gallery-images](../dataset/cases/html/GS601-gallery-images)

**html · Image secondaire hors écran**

Avant

```html
<img src="reef-4000.jpg" alt="Récif">
```

Après

```html
<img src="reef-800.webp" srcset="reef-400.webp 400w, reef-800.webp 800w"
     sizes="(max-width: 600px) 100vw, 400px" width="800" height="500"
     loading="lazy" alt="Récif">
```

**javascript · Next.js / JSX, conteneur de largeur maximale 400 px**

Avant

```jsx
export default function Reef() { return <img src="/reef-4000.jpg" alt="Récif" />; }
```

Après

```jsx
import Image from 'next/image';
export default function Reef() {
  return <Image src="/reef-800.webp" alt="Récif" width={800} height={500}
    sizes="(max-width: 600px) 100vw, 400px" style={{ width: '100%', height: 'auto' }} />;
}
```

**typescript · React / TSX**

Avant

```tsx
export function Reef({ alt }: { alt: string }) {
  return <img src="/reef-4000.jpg" alt={alt} />;
}
```

Après

```tsx
export function Reef({ alt }: { alt: string }) {
  return <img src="/reef-800.webp" alt={alt} width={800} height={500}
    loading="lazy" srcSet="/reef-400.webp 400w, /reef-800.webp 800w"
    sizes="(max-width: 600px) 100vw, 400px" />;
}
```

### GS602

**Import complet d’une dépendance lourde**

frontend · major · heuristic · De quelques Ko à plusieurs centaines de Ko selon le bundle

**Pourquoi** - Un import intégral peut embarquer locales, fonctions ou icônes inutilisées. En plus du transfert compressé, le navigateur doit décompresser, parser et compiler le code.

**Correction** - Utiliser l’API native ou un import d’entrée étroit. Vérifier le tree shaking avec le bundle de production et conserver les options de locale ou de précision métier.

**Quand conserver le code** - Un module ESM déjà correctement éliminé aboutit parfois au même bundle. Une bibliothèque complète peut être pertinente pour un ensemble complexe utilisé en grande partie.

**Références** - creedengo `GCI9` · RGESN 2024 `6.5` · 115 BP (RWEB) `RWEB_0015` · Linters `Lighthouse:unused-javascript` `lodash/import-scope`

**Cas de référence**

- [javascript/GS602-surf-schedule-imports](../dataset/cases/javascript/GS602-surf-schedule-imports)

**javascript · value est un Date valide, même fuseau et format attendu vérifié**

Avant

```javascript
import moment from 'moment';
const label = moment(value).locale('fr').format('L');
```

Après

```javascript
const dates = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'short' });
const label = dates.format(value);
```

**typescript**

Avant

```typescript
import _ from 'lodash';
const unique: string[] = _.uniq(tags);
```

Après

```typescript
const unique: string[] = [...new Set(tags)];
```

### GS603

**Vidéo ou animation chargée sans action**

frontend · major · heuristic · Jusqu’à un transfert et décodage complet par visite

**Pourquoi** - L’autoplay démarre le chargement et le décodage audio/vidéo même sans intention. Un GIF de 5 Mo téléchargé à chaque visite représente 5 Go pour 1 000 visites sans cache.

**Correction** - Afficher une miniature et laisser le lecteur natif démarrer sur action. Utiliser une vidéo compressée à la place d’un GIF lourd et désactiver les animations décoratives pour mouvement réduit.

**Quand conserver le code** - Une borne d’exposition ou une démonstration contrôlée peut nécessiter un lancement automatique. Vérifier le besoin, l’audio et la disponibilité d’un contrôle pause.

**Références** - creedengo `GCI36` · RGESN 2024 `4.1` `5.3` `5.4` · 115 BP (RWEB) `RWEB_0099` `RWEB_0106`

**Cas de référence**

- [html/GS603-dune-briefing-video](../dataset/cases/html/GS603-dune-briefing-video)

**css · Activer is-playing uniquement après action et préférer une vidéo pour une animation lourde**

Avant

```css
.preview { background-image: url('tour.gif'); }
```

Après

```css
.preview { background-image: url('tour-still.webp'); }
.preview.is-playing { background-image: url('tour.gif'); }
```

**html**

Avant

```html
<video src="tour.mp4" autoplay muted loop playsinline></video>
```

Après

```html
<video src="tour.mp4" controls preload="none" poster="tour.webp" playsinline></video>
```

### GS604

**Mutations DOM et mesures de layout entrelacées**

frontend · major · heuristic · Jusqu’à n recalculs synchrones → un par phase

**Pourquoi** - Écrire une propriété de géométrie invalide le layout puis lire `offsetWidth` peut forcer le navigateur à recalculer immédiatement. `innerHTML +=` reparcourt aussi le fragment croissant et peut recréer les nœuds.

**Correction** - Lire les dimensions en bloc puis appliquer les écritures. Lorsque le résultat dépend d’une écriture précédente, regrouper toutes ces écritures avant toutes les lectures. Insérer les nouveaux nœuds par lot.

**Quand conserver le code** - La dernière dimension peut dépendre de l’écriture précédente, ou les éléments peuvent être imbriqués. Vérifier la géométrie et les effets de rendu avant de réordonner.

**Références** - creedengo `GCI11` `GCI12` · 115 BP (RWEB) `RWEB_0044` `RWEB_0052` `RWEB_0057`

**Cas de référence**

- [javascript/GS604-gallery-dom-layout](../dataset/cases/javascript/GS604-gallery-dom-layout)
- [typescript/GS604-gallery-layout-model](../dataset/cases/typescript/GS604-gallery-layout-model)

**javascript · Cartes indépendantes pour le layout**

Avant

```javascript
for (const card of cards) {
  card.classList.add('expanded');
  record(card.offsetWidth);
}
```

Après

```javascript
for (const card of cards) card.classList.add('expanded');
for (const card of cards) record(card.offsetWidth);
```

**typescript · Noms en texte simple, préserver les nœuds et leurs listeners**

Avant

```typescript
for (const item of items) list.innerHTML += `<li>${item.name}</li>`;
```

Après

```typescript
const children = document.createDocumentFragment();
for (const item of items) {
  const li = document.createElement('li');
  li.textContent = item.name;
  children.append(li);
}
list.append(children);
```

### GS605

**Effet React réexécuté à chaque rendu**

frontend · major · heuristic · Rendu → effet → état → nouveau rendu

**Pourquoi** - Sans tableau de dépendances, React rejoue l’effet après chaque rendu validé. Si chaque réponse crée un nouvel état, une requête supplémentaire peut partir à chaque cycle.

**Correction** - Déclarer les valeurs réactives réellement utilisées et annuler les requêtes obsolètes. Calculer les valeurs dérivées pendant le rendu et mémoriser un calcul réellement coûteux si ses dépendances sont stables.

**Quand conserver le code** - Un effet qui doit synchroniser un système externe après chaque rendu est valide s’il ne relance pas le cycle. Strict Mode peut rejouer les effets en développement pour vérifier le nettoyage.

**Cas de référence**

- [javascript/GS605-room-exhibits-effect](../dataset/cases/javascript/GS605-room-exhibits-effect)

**javascript · React, loadBook importé et compatible AbortSignal**

Avant

```javascript
useEffect(() => {
  loadBook(bookId).then(setBook, setError);
});
```

Après

```javascript
useEffect(() => {
  const controller = new AbortController();
  loadBook(bookId, controller.signal).then(setBook, error => {
    if (!controller.signal.aborted) setError(error);
  });
  return () => controller.abort();
}, [bookId]);
```

**typescript · React, filtre pur et références stables**

Avant

```typescript
const [visible, setVisible] = useState<Book[]>([]);
useEffect(() => setVisible(expensiveFilter(books, filter)));
```

Après

```typescript
const visible = useMemo(() => expensiveFilter(books, filter), [books, filter]);
```

### GS606

**Polices web trop volumineuses**

frontend · major · heuristic · Dizaines de Ko par fichier, multipliées par variantes

**Pourquoi** - Chaque graisse et jeu de glyphes peut ajouter un transfert et du décodage. Une police bloquante retarde le texte ou entraîne un changement de métriques au swap.

**Correction** - Préférer une pile système ou servir quelques variantes WOFF2 et sous-ensembles réellement utiles. Prévoir des glyphes de repli et choisir `font-display` selon le rendu cible.

**Quand conserver le code** - Une police spécialisée peut être requise pour la lisibilité ou la couverture d’une langue. Un fichier variable peut dépasser la somme de deux variantes statiques utilisées.

**Références** - RGESN 2024 `4.8` · 115 BP (RWEB) `RWEB_0032` · Linters `@next/next/no-page-custom-font`

**Cas de référence**

- [html/GS606-visitor-guide-fonts](../dataset/cases/html/GS606-visitor-guide-fonts)

**css**

Avant

```css
@font-face { font-family: Brand; src: url('/brand-full.ttf'); }
body { font-family: Brand, sans-serif; }
```

Après

```css
@font-face {
  font-family: Brand;
  src: url('/brand-latin.woff2') format('woff2');
  font-weight: 400;
  font-display: swap;
}
body { font-family: Brand, system-ui, sans-serif; }
```

**html · La feuille ne déclare qu’une variante WOFF2 utile**

Avant

```html
<link rel="stylesheet" href="/fonts/all-families.css">
```

Après

```html
<link rel="stylesheet" href="/fonts/brand-regular.css">
```

### GS607

**Événements haute fréquence traités sans régulation**

frontend · major · heuristic · Une action par événement → une action par rafale ou créneau

**Pourquoi** - Le scroll et la saisie peuvent produire des dizaines d’événements par seconde. Lancer une recherche à chaque frappe consomme réseau, CPU serveur et rendus, même si les résultats sont déjà périmés.

**Correction** - Débouncer les recherches, annuler les anciennes demandes et ignorer les réponses obsolètes. Limiter les mises à jour visuelles à une par frame et utiliser `passive` pour les événements annulables non bloqués.

**Quand conserver le code** - Un clavier instrument, un jeu ou une validation locale accessible peut demander chaque entrée. `passive` est inadapté quand le handler doit appeler `preventDefault`.

**Références** - RGESN 2024 `4.9` · 115 BP (RWEB) `RWEB_0014`

**Cas de référence**

- [javascript/GS607-coastal-search-input](../dataset/cases/javascript/GS607-coastal-search-input)

**javascript · search doit gérer l’annulation et les erreurs**

Avant

```javascript
input.addEventListener('input', () => search(input.value));
```

Après

```javascript
let timer;
let pending;
input.addEventListener('input', () => {
  clearTimeout(timer);
  pending?.abort();
  pending = new AbortController();
  const { signal } = pending;
  timer = setTimeout(() => search(input.value, signal), 250);
});
```

**typescript · Calcul tiré de la position de la page, aucun preventDefault**

Avant

```typescript
window.addEventListener('wheel', updateViewport);
```

Après

```typescript
let frame: number | undefined;
window.addEventListener('wheel', () => {
  if (frame !== undefined) return;
  frame = requestAnimationFrame(() => { frame = undefined; updateViewport(); });
}, { passive: true });
```

### GS609

**Scripts tiers chargés sans nécessité**

frontend · major · heuristic · Plusieurs origines, téléchargements et tâches longues par visite

**Pourquoi** - Chaque fournisseur peut ajouter DNS/TLS, scripts, cookies, requêtes secondaires et tâches du thread principal. Trois bundles de 100 Ko font déjà 300 Ko avant leurs sous-requêtes.

**Correction** - Inventorier usage et coût, retirer les doublons, charger les intégrations facultatives quand l’utilisateur les active et utiliser une alternative de mesure minimale si suffisante.

**Quand conserver le code** - Un service tiers indispensable au paiement ou à l’accessibilité peut être requis sur l’écran concerné. Mesurer sa chaîne de dépendances et préserver l’action de l’utilisateur.

**Références** - RGESN 2024 `6.1` `6.5` · 115 BP (RWEB) `RWEB_0111` · Linters `Lighthouse:third-party-summary`

**Cas de référence**

- [html/GS609-booking-trackers](../dataset/cases/html/GS609-booking-trackers)

**html · Aucun indicateur métier ne dépend de ce traceur**

Avant

```html
<script src="https://tracker.example/engagement.js" async></script>
<p>Horaires et accès au musée</p>
```

Après

```html
<p>Horaires et accès au musée</p>
```

### GS610

**Animation CSS continue ou coûteuse pour le layout**

frontend · major · heuristic · Jusqu’à 60 recalculs de layout par seconde sur écran 60 Hz

**Pourquoi** - Animer `left`, `width` ou `top` peut déclencher layout et peinture à chaque image. Une boucle décorative continue alors même que la page n’a plus de mise à jour utile.

**Correction** - Préférer `transform` ou `opacity`, déclencher sur une action et limiter la durée. Prévoir `prefers-reduced-motion` et mesurer peinture, calques et batterie.

**Quand conserver le code** - Une animation qui modifie la géométrie réelle du document peut nécessiter le layout. Même une animation compositée utilise GPU et mémoire, donc borner la boucle.

**Références** - creedengo `GCI29` · RGESN 2024 `4.1` · 115 BP (RWEB) `RWEB_0009` `RWEB_0052`

**Cas de référence**

- [css/GS610-cockpit-alert-animation](../dataset/cases/css/GS610-cockpit-alert-animation)

**css**

Avant

```css
.marker { position: relative; animation: pulse 500ms alternate infinite; }
@keyframes pulse { to { left: 8px; } }
```

Après

```css
.marker.is-selected { animation: nudge 500ms ease-out; }
@keyframes nudge { 50% { transform: translateX(8px); } }
@media (prefers-reduced-motion: reduce) {
  .marker.is-selected { animation: none; }
}
```

### GS611

**Assets lourds conservés ou distribués**

frontend · major · heuristic · Un asset de 2 Mo remplacé par 200 Ko économise environ 1,8 Mo par transfert froid

**Pourquoi** - Les originaux peuvent gonfler clone, artefact et réseau même s’ils sont rarement demandés. Une grande dimension peut dominer le coût de décodage malgré une compression correcte.

**Correction** - Définir un budget par usage, générer des tailles adaptées en WebP/AVIF et convertir les polices web en WOFF2. Garder les originaux hors du build déployé et vérifier qualité et licences.

**Quand conserver le code** - Le seuil de 200 Ko est heuristique. L’impression, un zoom ou des images d’archive peuvent nécessiter un original, exposé par une action dédiée.

**Références** - creedengo `GCI31` · RGESN 2024 `5.1` `5.2` `6.1` · 115 BP (RWEB) `RWEB_0032` `RWEB_0049` · Linters `Lighthouse:modern-image-formats` · Autres <https://developers.google.com/speed/webp>

**css**

Avant

```css
@font-face { font-family: Display; src: url('/fonts/display.ttf'); }
```

Après

```css
@font-face {
  font-family: Display;
  src: url('/fonts/display.woff2') format('woff2');
  font-display: swap;
}
```

**html · Générer la miniature à partir de l’original archivé**

Avant

```html
<a href="/gallery/poster.jpg"><img src="/gallery/poster.jpg" alt="Affiche"></a>
```

Après

```html
<a href="/archives/poster.jpg">
  <img src="/gallery/poster-640.webp" width="640" height="480" alt="Affiche">
</a>
```

### GS612

**Scripts bloquants ou packs CSS complets**

frontend · major · heuristic · Le transfert et l’exécution du script synchrone bloquent le parseur

**Pourquoi** - Un script classique dans le head suspend le parseur jusqu’au téléchargement et à l’exécution. Un pack d’icônes ou de styles complet augmente le transfert et le travail d’analyse CSS.

**Correction** - Utiliser `defer` pour les scripts ordonnés et `async` pour les scripts indépendants. Inclure les styles utiles ou quelques SVG et contrôler l’ordre d’initialisation.

**Quand conserver le code** - Un script inline très court qui prépare le thème avant affichage peut éviter un flash. Les modules sont différés par défaut et `async` ne conserve pas l’ordre.

**Références** - creedengo `GCI9` · RGESN 2024 `6.5` · 115 BP (RWEB) `RWEB_0015` `RWEB_0035` `RWEB_0053` · Linters `@next/next/no-sync-scripts` `Lighthouse:unused-css-rules`

**Cas de référence**

- [html/GS612-shelter-page-assets](../dataset/cases/html/GS612-shelter-page-assets)

**html · Construire app-components.css avec les composants utilisés**

Avant

```html
<link rel="stylesheet" href="/vendor/bootstrap.min.css">
<script src="/app.js"></script>
```

Après

```html
<link rel="stylesheet" href="/app-components.css">
<script src="/app.js" defer></script>
```

## idle

### GS701

**Attente active sur une condition**

idle · major · static · Un cœur potentiellement saturé pendant l’attente

**Pourquoi** - Une boucle qui vérifie sans bloquer empêche le cœur de rester inactif et concurrence du travail utile. Une attente de 5 s peut consommer 5 s de CPU sur un cœur.

**Correction** - Attendre un événement, une condition, un canal ou une promesse et conserver timeout et annulation. Sous verrou de condition, revérifier le prédicat après un réveil.

**Quand conserver le code** - Un spin borné de quelques cycles dans une primitive de synchronisation bas niveau peut éviter un changement de contexte. Le coût dépend de la contention.

**Cas de référence**

- [cpp/GS701-instrument-ready](../dataset/cases/cpp/GS701-instrument-ready)
- [python/GS701-spin-polling](../dataset/cases/python/GS701-spin-polling)

**c · Threads C11, start_worker lance le producteur qui écrit ready et, dans la variante corrigée, signale cv sous verrou**

Avant

```c
void wait_ready(void) {
    atomic_bool ready = false;
    start_worker(&ready);
    while (!atomic_load(&ready)) {}
}
```

Après

```c
void wait_ready(void) {
    atomic_bool ready = false;
    start_worker_with_event(&ready, &lock, &cv);
    mtx_lock(&lock);
    while (!atomic_load(&ready)) cnd_wait(&cv, &lock);
    mtx_unlock(&lock);
}
```

**cpp · C++20, le producteur écrit true dans ready puis appelle ready.notify_one()**

Avant

```cpp
void wait_ready(std::atomic<bool>& ready) {
    while (!ready.load(std::memory_order_acquire)) {}
}
```

Après

```cpp
void wait_ready(std::atomic<bool>& ready) {
    ready.wait(false, std::memory_order_acquire);
}
```

**csharp · ManualResetEventSlim, attente bloquante**

Avant

```csharp
while (!ready.IsSet) Thread.SpinWait(32);
```

Après

```csharp
ready.Wait(ct);
```

**go · Canal fermé par le producteur**

Avant

```go
for !ready.Load() {}
```

Après

```go
<-readyCh
```

**java · CountDownLatch**

Avant

```java
while (latch.getCount() > 0) Thread.onSpinWait();
```

Après

```java
latch.await();
```

**javascript · Promesse résolue par le producteur**

Avant

```javascript
while (!ready()) { /* attente */ }
```

Après

```javascript
await readyPromise;
```

**php · Adapter à une file avec lecture bloquante**

Avant

```php
while (!$job->isReady()) {}
```

Après

```php
$result = $queue->reserve($timeout);
```

**python · threading.Event**

Avant

```python
while not ready.is_set():
    pass
```

Après

```python
ready.wait()
```

**rust · Condvar, le producteur écrit sous verrou puis notifie**

Avant

```rust
while !ready.load(Ordering::Acquire) { std::hint::spin_loop(); }
```

Après

```rust
let guard = mutex.lock()?;
let _guard = event.wait_while(guard, |ready| !*ready)?;
```

**typescript · Promesse résolue par le producteur**

Avant

```typescript
while (!ready()) { /* attente */ }
```

Après

```typescript
const result: Result = await readyPromise;
```

### GS702

**Intervalle actif sans nettoyage ou hors visibilité**

idle · major · heuristic · À 1 Hz, 3 600 réveils supprimables par heure masquée

**Pourquoi** - Un timer retient son callback et peut réveiller CPU et réseau. Plusieurs montages SPA sans nettoyage multiplient les timers et leurs effets.

**Correction** - Démarrer sur visibilité ou montage, arrêter sur masquage et démontage et annuler l’E/S en cours si elle n’est plus utile. Préférer un événement si la donnée change rarement.

**Quand conserver le code** - Une tâche de fond explicite peut rester requise. Les navigateurs brident certains timers masqués, avec des règles variables et un effet incomplet.

**Références** - creedengo `GCI536` · 115 BP (RWEB) `RWEB_0047`

**Cas de référence**

- [javascript/GS702-hidden-tab-polling](../dataset/cases/javascript/GS702-hidden-tab-polling)

**javascript**

Avant

```javascript
const timer = setInterval(refresh, 1000);
```

Après

```javascript
let timer;
function sync() {
  clearInterval(timer);
  if (!document.hidden) timer = setInterval(refresh, 1000);
}
document.addEventListener('visibilitychange', sync);
sync();
return () => {
  clearInterval(timer);
  document.removeEventListener('visibilitychange', sync);
};
```

**typescript · React, cleanup à chaque changement et démontage**

Avant

```typescript
useEffect(() => { window.setInterval(refresh, 1000); }, [refresh]);
```

Après

```typescript
useEffect(() => {
  const timer = window.setInterval(refresh, 1000);
  return () => window.clearInterval(timer);
}, [refresh]);
```

### GS703

**Création d’un thread par tâche**

idle · major · heuristic · Threads simultanés O(tâches) → O(workers)

**Pourquoi** - Un thread système réserve une pile et ajoute ordonnancement et changements de contexte. Une rafale de 1 000 tâches peut créer 1 000 piles et saturer la machine.

**Correction** - Choisir un pool et une file bornés, fixer la capacité selon CPU ou dépendance aval, propager les erreurs et définir la stratégie de saturation.

**Quand conserver le code** - Les threads virtuels Java et tâches async sont plus légers, mais l’accès aux ressources aval doit rester borné. Une tâche isolée qui doit vivre longtemps peut avoir un thread dédié.

**csharp · Tâches CPU, utiliser Parallel.ForEachAsync pour les E/S**

Avant

```csharp
foreach (var row in rows) new Thread(() => Process(row)).Start();
```

Après

```csharp
Parallel.ForEach(rows, new ParallelOptions { MaxDegreeOfParallelism = 4 }, Process);
```

**java · Java 21, exécution appelant en cas de saturation**

Avant

```java
for (var row : rows) new Thread(() -> process(row)).start();
```

Après

```java
try (var pool = new ThreadPoolExecutor(4, 4, 0, TimeUnit.SECONDS,
        new ArrayBlockingQueue<>(64), new ThreadPoolExecutor.CallerRunsPolicy())) {
    for (var row : rows) pool.execute(() -> process(row));
}
```

**python · Python 3.14, pour tâches d’E/S**

Avant

```python
threads = [Thread(target=process, args=(row,)) for row in rows]
for thread in threads: thread.start()
for thread in threads: thread.join()
```

Après

```python
with ThreadPoolExecutor(max_workers=8) as pool:
    for _ in pool.map(process, rows, buffersize=16):
        pass
```

### GS704

**Capteurs actifs en continu ou précision excessive**

idle · major · heuristic · Durée active continue → durée des actions utiles

**Pourquoi** - La haute précision peut activer GNSS et d’autres capteurs, réveiller le SoC et consommer même quand aucun nouvel affichage ne dépend d’une position.

**Correction** - Demander une mesure ponctuelle ou réutiliser une mesure assez récente. En suivi, limiter précision et durée et arrêter via `clearWatch` ou nettoyage d’événements.

**Quand conserver le code** - Une navigation active ou une mesure terrain demandant la précision peut nécessiter un suivi continu. Donner un contrôle d’arrêt et préciser la durée utile.

**Références** - RGESN 2024 `6.6`

**Cas de référence**

- [javascript/GS704-surf-position](../dataset/cases/javascript/GS704-surf-position)

**javascript · Position ponctuelle**

Avant

```javascript
navigator.geolocation.watchPosition(update, onError, { enableHighAccuracy: true });
```

Après

```javascript
navigator.geolocation.getCurrentPosition(update, onError, {
  enableHighAccuracy: false, maximumAge: 60_000, timeout: 5000
});
```

**typescript · Service actif seulement pendant l’écran de suivi**

Avant

```typescript
navigator.geolocation.watchPosition(update, onError, { enableHighAccuracy: true });
```

Après

```typescript
const watch: number = navigator.geolocation.watchPosition(update, onError, {
  enableHighAccuracy: false, maximumAge: 30_000
});
return () => navigator.geolocation.clearWatch(watch);
```

### GS705

**Attente GPU synchrone dans le rendu répété**

idle · major · heuristic · Attente globale ou immédiate à chaque tour → attente ciblée lors de la réutilisation

**Pourquoi** - Attendre que le GPU termine tout son travail, ou attendre immédiatement une fence fraîchement soumise, peut empêcher le chevauchement entre préparation CPU et exécution GPU.

**Correction** - Conserver plusieurs jeux de ressources en vol et attendre seulement la fence du jeu à réutiliser. Garder les dépendances, la synchronisation de présentation et la gestion des erreurs.

**Quand conserver le code** - Une attente globale peut être nécessaire au démontage ou à la recréation de ressources hors du chemin normal. Vérifier les contraintes de latence et de mémoire et mesurer les chronologies CPU et GPU à cadence comparable.

**Références** - Autres <https://docs.vulkan.org/samples/latest/samples/performance/wait_idle/README.html>

**Cas de référence**

- [cpp/GS705-frame-queue](../dataset/cases/cpp/GS705-frame-queue)

**c · Vulkan, slots de ressources et fences déjà initialisés**

Avant

```c
while (keep_running()) {
    record_frame(slot);
    submit_frame(slot);
    vkQueueWaitIdle(queue);
}
```

Après

```c
while (keep_running()) {
    wait_and_reset_slot(slot);
    record_frame(slot);
    submit_frame(slot);
    slot = (slot + 1) % frame_slots;
}
```

**cpp · Vulkan, slots de ressources et fences déjà initialisés**

Avant

```cpp
void drawFrame() {
    record_frame(slot);
    submit_frame(slot);
    vkDeviceWaitIdle(device);
}
```

Après

```cpp
void drawFrame() {
    wait_and_reset_slot(slot);
    record_frame(slot);
    submit_frame(slot);
    slot = (slot + 1) % frame_slots;
}
```

## infra

### GS801

**Image de conteneur inutilement lourde**

infra · major · heuristic · De dizaines à centaines de Mo par image selon les couches

**Pourquoi** - Le SDK, la compilation et les caches de paquets voyagent avec chaque pull froid et gonflent stockage et analyse. Une couche ancienne reste distribuée même si elle est effacée dans une couche ultérieure.

**Correction** - Compiler en multi-stage, copier seulement l’artefact et utiliser une base d’exécution compatible. Nettoyer les caches dans le `RUN` qui les crée et limiter le contexte de build.

**Quand conserver le code** - Une image de diagnostic peut nécessiter outils et symboles. Une image minimaliste restrictive peut manquer d’ICU, de certificats ou de composants natifs de l’application.

**Références** - RGESN 2024 `3.1`

**Cas de référence**

- [dockerfile/GS801-museum-container](../dataset/cases/dockerfile/GS801-museum-container)

**dockerfile · ASP.NET Core**

Avant

```dockerfile
FROM mcr.microsoft.com/dotnet/sdk:10.0
WORKDIR /app
COPY . .
RUN dotnet publish -c Release -o /publish
ENTRYPOINT ["dotnet", "/publish/Museum.dll"]
```

Après

```dockerfile
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src
COPY . .
RUN dotnet publish -c Release -o /publish
FROM mcr.microsoft.com/dotnet/aspnet:10.0
WORKDIR /app
COPY --from=build /publish/ .
ENTRYPOINT ["dotnet", "Museum.dll"]
```

### GS802

**Configuration de développement active en production**

infra · major · heuristic · Surcoût dépendant du bundle, du logging et de la charge

**Pourquoi** - Watchers, diagnostics, symboles téléchargés et logs peuvent accroître CPU, fichiers observés et octets envoyés. Les builds de développement JS désactivent souvent des optimisations de bundle.

**Correction** - Activer la configuration de production au build et au runtime. Garder les symboles et sourcemaps hors des assets publics si réservés à l’observabilité et vérifier la configuration effective déployée.

**Quand conserver le code** - Un diagnostic temporaire et ciblé peut nécessiter davantage de journaux. Les symboles stockés séparément ne rendent pas forcément le runtime plus lent.

**Références** - 115 BP (RWEB) `RWEB_0077` `RWEB_0087`

**Cas de référence**

- [dockerfile/GS802-cockpit-production-build](../dataset/cases/dockerfile/GS802-cockpit-production-build)

**csharp · ASP.NET Core, middleware configuré après Build()**

Avant

```csharp
app.UseDeveloperExceptionPage();
```

Après

```csharp
if (app.Environment.IsDevelopment()) app.UseDeveloperExceptionPage();
```

**dockerfile · Assets construits en amont et script start de production**

Avant

```dockerfile
CMD ["npm", "run", "dev"]
```

Après

```dockerfile
ENV NODE_ENV=production
CMD ["npm", "start"]
```

**go · Le mux public ne monte que les routes applicatives**

Avant

```go
http.ListenAndServe(publicAddr, debugMux)
```

Après

```go
http.ListenAndServe(publicAddr, appMux)
```

**java · Configuration Spring Boot de production**

Avant

```java
logging.level.root=DEBUG
```

Après

```java
logging.level.root=INFO
```

**javascript · Configuration de build, lancer le build avec NODE_ENV=production**

Avant

```javascript
const mode = 'development';
```

Après

```javascript
const mode = process.env.NODE_ENV === 'development' ? 'development' : 'production';
```

**php · Laravel, regénérer le cache de configuration**

Avant

```php
APP_ENV=local
APP_DEBUG=true
```

Après

```php
APP_ENV=production
APP_DEBUG=false
```

**python · Django, activer explicitement uniquement en développement**

Avant

```python
DEBUG = True
```

Après

```python
DEBUG = os.environ.get('DJANGO_DEBUG') == '1'
```

**rust · Profil Rust release, vérifier la politique de dépassement des entiers**

Avant

```rust
cargo run
```

Après

```rust
cargo build --release
./target/release/museum
```

**typescript · Vite, si les cartes ne sont pas collectées par l’observabilité**

Avant

```typescript
export default defineConfig({ build: { sourcemap: true } });
```

Après

```typescript
export default defineConfig({ build: { sourcemap: false } });
```

## ai

### GS901

**Appels IA multipliés ou budget de génération excessif**

ai · major · llm · Dédupliquer n requêtes ramène leur nombre à u entrées distinctes

**Pourquoi** - Chaque appel encode le contexte, exécute l’inférence et décode la sortie token par token. Un batch peut réduire le trafic et améliorer l’occupation de l’accélérateur, avec un coût par token toujours dépendant du modèle.

**Correction** - Dédupliquer et regrouper les entrées compatibles, choisir le modèle le plus petit atteignant le seuil qualité, limiter entrée et sortie, puis mesurer tokens, latence et taux de succès.

**Quand conserver le code** - Les requêtes interactives à contraintes de latence ou d’isolement peuvent éviter un batch. Un plafond trop faible tronque la réponse. Préserver les tirages indépendants et les erreurs par item.

**Cas de référence**

- [javascript/GS901-catalog-label-batch](../dataset/cases/javascript/GS901-catalog-label-batch)
- [python/GS901-batched-captions](../dataset/cases/python/GS901-batched-captions)

**javascript · Adaptateur applicatif, lot borné et sortie par entrée**

Avant

```javascript
const labels = [];
for (const text of texts) labels.push(await classify(text, { model: 'large' }));
```

Après

```javascript
const unique = [...new Set(texts)];
const labelsByText = await classifyBatch(unique, { model: 'small', maxOutputTokens: 16 });
const labels = texts.map(text => labelsByText.get(text));
```

**python · Adaptateur applicatif, modèle et plafond évalués**

Avant

```python
labels = [classify(text, model='large') for text in texts]
```

Après

```python
keys = list(dict.fromkeys(texts))
by_text = classify_batch(keys, model='small', max_output_tokens=16)
labels = [by_text[text] for text in texts]
```

**typescript · Adaptateur applicatif, traiter explicitement les erreurs ou entrées manquantes**

Avant

```typescript
const labels: Label[] = [];
for (const text of texts) labels.push(await classify(text, { model: 'large' }));
```

Après

```typescript
const unique = [...new Set<string>(texts)];
const results: Map<string, Label> = await classifyBatch(unique, {
  model: 'small', maxOutputTokens: 16
});
const labels = texts.map(text => results.get(text));
```

### GS902

**Résultats IA stables recalculés**

ai · major · llm · Calculs ≈ requêtes × (1 − taux de hit)

**Pourquoi** - Une requête identique fait à nouveau préremplissage, décodage et transferts. À 90 % de hits, environ 9 appels sur 10 sont évités si le résultat est réutilisable.

**Correction** - Mettre en cache par périmètre, révision du modèle, prompt, paramètres, version des sources et entrée normalisée. Définir TTL, taille, invalidation et politique de données sensibles.

**Quand conserver le code** - Éviter le cache si la réponse dépend d’une autorisation variable, d’un outil en temps réel ou d’échantillons stochastiques indépendants. Une température nulle ne garantit pas la reproductibilité entre versions.

**javascript · lru-cache, coalescer les miss sur service fortement concurrent**

Avant

```javascript
const label = (text, scope, revision) => infer({ text, scope, revision });
```

Après

```javascript
const outputs = new LRUCache({ max: 1024, ttl: 300_000 });
async function label(text, scope, revision) {
  const key = JSON.stringify([scope, revision, text]);
  const cached = outputs.get(key);
  if (cached !== undefined) return cached;
  const value = await infer({ text, scope, revision });
  outputs.set(key, value);
  return value;
}
```

**python · revision inclut modèle, prompt, réglages et sources**

Avant

```python
def label(text, scope, revision):
    return infer(text, scope=scope, revision=revision)
```

Après

```python
@cachetools.func.ttl_cache(maxsize=1024, ttl=300)
def label(text, scope, revision):
    return infer(text, scope=scope, revision=revision)
```

**typescript · lru-cache, périmètre opaque et révision complète**

Avant

```typescript
const label = (text: string, scope: string, revision: string) =>
  infer({ text, scope, revision });
```

Après

```typescript
const outputs = new LRUCache<string, Label>({ max: 1024, ttl: 300_000 });
async function label(text: string, scope: string, revision: string): Promise<Label> {
  const key = JSON.stringify([scope, revision, text]);
  const cached = outputs.get(key);
  if (cached !== undefined) return cached;
  const value = await infer({ text, scope, revision });
  outputs.set(key, value);
  return value;
}
```
