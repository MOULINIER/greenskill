# Règles GreenSkill · ai

<!-- Généré par tools/build_kb.py depuis kb/rules/. -->

## GS901

**Appels IA multipliés ou budget de génération excessif**

ai · major · llm · Dédupliquer n requêtes ramène leur nombre à u entrées distinctes

**Pourquoi** — Chaque appel encode le contexte, exécute l’inférence et décode la sortie token par token. Un batch peut réduire le trafic et améliorer l’occupation de l’accélérateur, avec un coût par token toujours dépendant du modèle.

**Correction** — Dédupliquer et regrouper les entrées compatibles, choisir le modèle le plus petit atteignant le seuil qualité, limiter entrée et sortie, puis mesurer tokens, latence et taux de succès.

**Quand conserver le code** — Les requêtes interactives à contraintes de latence ou d’isolement peuvent éviter un batch. Un plafond trop faible tronque la réponse. Préserver les tirages indépendants et les erreurs par item.

**Cas de référence**

- [javascript/GS901-catalog-label-batch](../../../../../dataset/cases/javascript/GS901-catalog-label-batch)
- [python/GS901-batched-captions](../../../../../dataset/cases/python/GS901-batched-captions)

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

## GS902

**Résultats IA stables recalculés**

ai · major · llm · Calculs ≈ requêtes × (1 − taux de hit)

**Pourquoi** — Une requête identique fait à nouveau préremplissage, décodage et transferts. À 90 % de hits, environ 9 appels sur 10 sont évités si le résultat est réutilisable.

**Correction** — Mettre en cache par périmètre, révision du modèle, prompt, paramètres, version des sources et entrée normalisée. Définir TTL, taille, invalidation et politique de données sensibles.

**Quand conserver le code** — Éviter le cache si la réponse dépend d’une autorisation variable, d’un outil en temps réel ou d’échantillons stochastiques indépendants. Une température nulle ne garantit pas la reproductibilité entre versions.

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
