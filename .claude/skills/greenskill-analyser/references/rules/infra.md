# Règles GreenSkill · infra

<!-- Généré par tools/build_kb.py depuis kb/rules/. -->

## GS801

**Image de conteneur inutilement lourde**

infra · major · heuristic · De dizaines à centaines de Mo par image selon les couches

**Pourquoi** — Le SDK, la compilation et les caches de paquets voyagent avec chaque pull froid et gonflent stockage et analyse. Une couche ancienne reste distribuée même si elle est effacée dans une couche ultérieure.

**Correction** — Compiler en multi-stage, copier seulement l’artefact et utiliser une base d’exécution compatible. Nettoyer les caches dans le `RUN` qui les crée et limiter le contexte de build.

**Quand conserver le code** — Une image de diagnostic peut nécessiter outils et symboles. Une image minimaliste restrictive peut manquer d’ICU, de certificats ou de composants natifs de l’application.

**Références** — RGESN 2024 `3.1`

**Cas de référence**

- [dockerfile/GS801-museum-container](../../../../../dataset/cases/dockerfile/GS801-museum-container)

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

## GS802

**Configuration de développement active en production**

infra · major · heuristic · Surcoût dépendant du bundle, du logging et de la charge

**Pourquoi** — Watchers, diagnostics, symboles téléchargés et logs peuvent accroître CPU, fichiers observés et octets envoyés. Les builds de développement JS désactivent souvent des optimisations de bundle.

**Correction** — Activer la configuration de production au build et au runtime. Garder les symboles et sourcemaps hors des assets publics si réservés à l’observabilité et vérifier la configuration effective déployée.

**Quand conserver le code** — Un diagnostic temporaire et ciblé peut nécessiter davantage de journaux. Les symboles stockés séparément ne rendent pas forcément le runtime plus lent.

**Références** — 115 BP (RWEB) `RWEB_0077` `RWEB_0087`

**Cas de référence**

- [dockerfile/GS802-cockpit-production-build](../../../../../dataset/cases/dockerfile/GS802-cockpit-production-build)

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
