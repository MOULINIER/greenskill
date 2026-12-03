# Règles GreenSkill · db

<!-- Généré par tools/build_kb.py depuis kb/rules/. -->

## GS501

**Requêtes SQL ou relations ORM dans une boucle**

db · major · heuristic · 1+n requêtes → 1 ou 2 par page

**Pourquoi** - Une requête charge les parents puis chaque accès ou lookup envoie une requête supplémentaire. Les allers-retours, exécutions et parsings se multiplient même sur une relation indexée.

**Correction** - Charger les relations et projections par page avec un JOIN ou des lots IN. Vérifier le nombre de requêtes et la cardinalité, car joindre plusieurs collections multiplie les lignes.

**Quand conserver le code** - En pagination très petite, des relations rarement accédées peuvent justifier le lazy. Pour plusieurs grandes collections, charger par requêtes séparées et borner les paramètres IN.

**Références** - creedengo `GCI1` `GCI72` · 115 BP (RWEB) `RWEB_0065` · Linters `Semgrep:python.django.performance.access-foreign-keys`

**Cas de référence**

- [c/GS501-archive-sections](../../../../../dataset/cases/c/GS501-archive-sections)
- [cpp/GS501-asset-index](../../../../../dataset/cases/cpp/GS501-asset-index)
- [csharp/GS501-lease-receipt-join](../../../../../dataset/cases/csharp/GS501-lease-receipt-join)
- [javascript/GS501-room-attendance](../../../../../dataset/cases/javascript/GS501-room-attendance)
- [php/GS501-exhibit-room-query](../../../../../dataset/cases/php/GS501-exhibit-room-query)
- [php/GS501-exhibit-room-template](../../../../../dataset/cases/php/GS501-exhibit-room-template)
- [python/GS501-sqlite-n-plus-one](../../../../../dataset/cases/python/GS501-sqlite-n-plus-one)
- [typescript/GS501-typed-room-attendance](../../../../../dataset/cases/typescript/GS501-typed-room-attendance)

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

## GS502

**Projection SQL trop large**

db · major · static · Gain proportionnel aux colonnes écartées

**Pourquoi** - `SELECT *` force le serveur à lire et encoder les champs inutiles, augmente les copies client et peut exclure un plan couvert par un index. Une colonne BLOB peut dominer le coût.

**Correction** - Lister les colonnes attendues avec alias explicites. Garder la projection cohérente avec le décodeur et le contrat du client.

**Quand conserver le code** - `COUNT(*)` ne lit pas toutes les colonnes et `EXISTS (SELECT *)` ignore en général la projection. Une exportation complète peut exiger tous les champs.

**Références** - creedengo `GCI74` · 115 BP (RWEB) `RWEB_0017` · Linters `SQLFluff:AM04`

**Cas de référence**

- [php/GS502-spot-profile-projection](../../../../../dataset/cases/php/GS502-spot-profile-projection)
- [sql/GS502-exhibit-projection](../../../../../dataset/cases/sql/GS502-exhibit-projection)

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

## GS503

**Filtre ou agrégat déplacé vers l’application**

db · major · heuristic · Un agrégat fait passer le transfert de n lignes à une seule

**Pourquoi** - Matérialiser les lignes pour compter ou filtrer impose réseau, décodage et allocations avant de jeter la plupart des données. Le SGBD peut exploiter index et agrégations natives.

**Correction** - Appliquer `Where`, `Count`, `Exists` ou `GROUP BY` avant la matérialisation. Vérifier le SQL émis, la sémantique de NULL, le fuseau et la collation.

**Quand conserver le code** - Conserver le calcul client si le prédicat est impossible à traduire ou si la collection est déjà nécessaire en mémoire. Réduire alors le transfert avec un préfiltre équivalent.

**Références** - 115 BP (RWEB) `RWEB_0017` `RWEB_0066` · Linters `Semgrep:upsell-count`

**Cas de référence**

- [php/GS503-published-exhibit-count](../../../../../dataset/cases/php/GS503-published-exhibit-count)
- [python/GS503-sqlite-aggregation](../../../../../dataset/cases/python/GS503-sqlite-aggregation)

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

## GS504

**Insertions unitaires sans lot ni transaction**

db · major · heuristic · n commits → 1 par lot

**Pourquoi** - En autocommit, chaque INSERT peut déclencher son aller-retour et sa synchronisation du journal. Un lot de 100 réduit jusqu’à 100 validations séparées à une validation.

**Correction** - Utiliser batch du driver, insert multi-valeurs, COPY ou BulkCopy selon le moteur. Borner le lot par paramètres et bytes, puis définir l’atomicité et le traitement des erreurs.

**Quand conserver le code** - Une transaction géante allonge les verrous et le journal. Préserver les événements, valeurs par défaut et identifiants générés si le chemin bulk les traite différemment.

**Références** - 115 BP (RWEB) `RWEB_0065`

**Cas de référence**

- [csharp/GS504-batch-receipt-inserts](../../../../../dataset/cases/csharp/GS504-batch-receipt-inserts)
- [javascript/GS504-telemetry-transaction](../../../../../dataset/cases/javascript/GS504-telemetry-transaction)
- [php/GS504-telemetry-ingest-transaction](../../../../../dataset/cases/php/GS504-telemetry-ingest-transaction)
- [python/GS504-sqlite-batch-insert](../../../../../dataset/cases/python/GS504-sqlite-batch-insert)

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

## GS505

**Liste de résultats sans limite**

db · major · heuristic · Lignes en mémoire O(total) → O(taille de page)

**Pourquoi** - Une liste non bornée expose coût et mémoire à la taille de table. Un OFFSET profond peut toujours faire parcourir les N lignes précédentes même si la page ne contient que 50 objets.

**Correction** - Borner la taille de page, imposer un ordre unique et retourner un curseur. Indexer l’ordre de pagination, par exemple `(date, id)` pour départager les égalités.

**Quand conserver le code** - Un export complet peut utiliser un curseur serveur ou un flux en tâche dédiée. Définir les garanties quand les données changent durant la pagination.

**Références** - creedengo `GCI24` · 115 BP (RWEB) `RWEB_0017`

**Cas de référence**

- [php/GS505-exhibit-catalog-pages](../../../../../dataset/cases/php/GS505-exhibit-catalog-pages)
- [sql/GS505-session-pagination](../../../../../dataset/cases/sql/GS505-session-pagination)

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

## GS506

**Prédicat non exploitable par un index ordinaire**

db · major · heuristic · Scan O(n) → recherche O(log n + résultats) si sélective

**Pourquoi** - Une fonction sur la colonne ou un motif avec joker initial empêche souvent une recherche directe par B-tree. Sur une table volumineuse, le moteur recalcule et examine chaque ligne.

**Correction** - Réécrire une date en plage semi-ouverte sur la colonne brute, ou utiliser un index d’expression ou trigramme adapté. Comparer les plans réels avec les paramètres de production.

**Quand conserver le code** - Une table petite ou une condition peu sélective justifie un scan. Une recherche de sous-chaîne exige la même sémantique après correction et ne devient pas une recherche de préfixe.

**Références** - 115 BP (RWEB) `RWEB_0066`

**Cas de référence**

- [sql/GS506-accession-suffix](../../../../../dataset/cases/sql/GS506-accession-suffix)
- [sql/GS506-indexed-year-range](../../../../../dataset/cases/sql/GS506-indexed-year-range)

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

## GS507

**Connexion à la base sans réutilisation**

db · major · heuristic · Jusqu’à n connexions physiques → quelques connexions durables

**Pourquoi** - Une connexion physique initie TCP, parfois TLS puis authentification et état de session. Les ouvertures répétées consomment des files, des sockets et des ressources SGBD.

**Correction** - Créer un pool borné au démarrage par périmètre de connexion et emprunter pour la durée de la transaction. Fermer le handle logique, remettre l’état de session à zéro et borner l’attente.

**Quand conserver le code** - ADO.NET et certains pilotes mutualisent déjà les connexions par chaîne. L’ouverture et la fermeture logique par requête sont alors souhaitables. SQLite local a d’autres coûts et règles de concurrence.

**Références** - 115 BP (RWEB) `RWEB_0024`

**Cas de référence**

- [php/GS507-probe-status-connection](../../../../../dataset/cases/php/GS507-probe-status-connection)
- [python/GS507-sqlite-connection](../../../../../dataset/cases/python/GS507-sqlite-connection)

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

## GS508

**Tri aléatoire complet ou comptage pour tester l’existence**

db · major · heuristic · Un test d’existence passe de n correspondances à au plus une

**Pourquoi** - `ORDER BY RAND()` attribue une valeur aléatoire à chaque candidat et inspecte tous les candidats, même si le moteur utilise un tri top-N. `COUNT(*)` parcourt toutes les correspondances logiques pour donner leur nombre.

**Correction** - Utiliser EXISTS pour un booléen. Pour la sélection aléatoire, préciser si l’uniformité et la taille sont requises, puis choisir un échantillonnage adapté ou un index auxiliaire.

**Quand conserver le code** - Un échantillon de pages peut être déséquilibré et vide. Un `ORDER BY RANDOM()` sur un petit ensemble filtré peut rester le bon choix pour tirer uniformément.

**Références** - 115 BP (RWEB) `RWEB_0066`

**Cas de référence**

- [sql/GS508-kiosk-draw-and-existence](../../../../../dataset/cases/sql/GS508-kiosk-draw-and-existence)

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

## GS509

**Index absent sur une requête fréquente**

db · major · heuristic · Recherche sélective O(n) → O(log n + k)

**Pourquoi** - Sans index utilisable, un filtre peut parcourir toute la table et un tri demande mémoire ou disque. L’index accélère la lecture sélective mais augmente le volume disque et le coût de chaque écriture.

**Correction** - Vérifier le plan réel et la sélectivité. Indexer dans l’ordre des colonnes d’égalité puis plage ou tri, en tenant compte des index existants et du coût de migration.

**Quand conserver le code** - Une petite table, un filtre non sélectif ou des écritures dominantes favorisent parfois le scan. Le schéma analysé peut omettre les index du déploiement.

**Références** - 115 BP (RWEB) `RWEB_0066`

**Cas de référence**

- [sql/GS509-telemetry-indexes](../../../../../dataset/cases/sql/GS509-telemetry-indexes)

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

## GS510

**Traitement SQL ligne par ligne**

db · major · heuristic · n recherches et écritures → une opération ensembliste

**Pourquoi** - Le curseur répète interprétation et accès pour chaque ligne. Une UDF scalaire peut empêcher une optimisation globale, rendre le prédicat opaque et bloquer la parallélisation si elle n’est pas inlinée.

**Correction** - Écrire `UPDATE` avec JOIN, `INSERT SELECT` ou une agrégation. Dédupliquer la source par clé, conserver la logique d’erreurs et vérifier le plan avec et sans inlining.

**Quand conserver le code** - Certaines actions ont un ordre ou un effet externe par ligne. Traiter alors par lots et documenter les verrous et reprises. Un moteur peut déjà inliner une UDF simple.

**Références** - 115 BP (RWEB) `RWEB_0066`

**Cas de référence**

- [sql/GS510-archive-badges](../../../../../dataset/cases/sql/GS510-archive-badges)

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

## GS511

**Chargement et suivi ORM disproportionnés**

db · major · heuristic · Jusqu’à p × a × b lignes pour deux collections jointes

**Pourquoi** - La lecture suivie alloue des entrées de suivi et parfois des snapshots. Les deux collections sœurs de tailles a et b d’un parent peuvent multiplier les lignes jointes, chaque ligne répétant les champs du parent.

**Correction** - Projeter les champs lus et filtrer avant matérialisation. En EF, utiliser AsNoTracking pour les entités en lecture et AsSplitQuery pour plusieurs collections. Revoir la cohérence entre requêtes et le coût des allers-retours.

**Quand conserver le code** - Conserver le suivi pour écriture et résolution d’identité si nécessaire. Sur un petit graphe, un JOIN unique peut être plus rapide. L’utilisation d’une transaction peut être nécessaire pour un instantané cohérent.

**Cas de référence**

- [csharp/GS511-filter-outstanding-receipts](../../../../../dataset/cases/csharp/GS511-filter-outstanding-receipts)
- [csharp/GS511-lease-receipt-navigation](../../../../../dataset/cases/csharp/GS511-lease-receipt-navigation)
- [csharp/GS511-readonly-receipt-tracking](../../../../../dataset/cases/csharp/GS511-readonly-receipt-tracking)
- [php/GS511-surf-session-spots](../../../../../dataset/cases/php/GS511-surf-session-spots)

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
