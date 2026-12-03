# Règles GreenSkill · frontend

<!-- Généré par tools/build_kb.py depuis kb/rules/. -->

## GS601

**Images web non adaptées à l’affichage**

frontend · major · heuristic · Rapport de pixels = (largeur source / largeur cible)² à ratio constant

**Pourquoi** — Un carré de 4 000 px décodé pour 400 px contient 100 fois plus de pixels et peut réserver environ 64 Mo en RGBA. Une image hors écran chargée tôt concurrence les ressources visibles.

**Correction** — Fournir tailles, `srcset` et `sizes`, utiliser un format compressé adapté et différer les images hors écran. Réserver la taille avec `width` et `height`.

**Quand conserver le code** — L’image principale au-dessus de la ligne de flottaison doit généralement partir tôt. Les logos SVG, illustrations avec transparence et détails photo ont des contraintes distinctes.

**Références** — creedengo `GCI31` · RGESN 2024 `5.1` `5.2` `6.4` `6.5` · 115 BP (RWEB) `RWEB_0048` `RWEB_0049` `RWEB_0051` · Linters `@next/next/no-img-element` `Lighthouse:offscreen-images` `Lighthouse:uses-responsive-images` · Autres <https://developers.google.com/speed/webp>

**Cas de référence**

- [html/GS601-gallery-images](../../../../../dataset/cases/html/GS601-gallery-images)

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

## GS602

**Import complet d’une dépendance lourde**

frontend · major · heuristic · De quelques Ko à plusieurs centaines de Ko selon le bundle

**Pourquoi** — Un import intégral peut embarquer locales, fonctions ou icônes inutilisées. En plus du transfert compressé, le navigateur doit décompresser, parser et compiler le code.

**Correction** — Utiliser l’API native ou un import d’entrée étroit. Vérifier le tree shaking avec le bundle de production et conserver les options de locale ou de précision métier.

**Quand conserver le code** — Un module ESM déjà correctement éliminé aboutit parfois au même bundle. Une bibliothèque complète peut être pertinente pour un ensemble complexe utilisé en grande partie.

**Références** — creedengo `GCI9` · RGESN 2024 `6.5` · 115 BP (RWEB) `RWEB_0015` · Linters `Lighthouse:unused-javascript` `lodash/import-scope`

**Cas de référence**

- [javascript/GS602-surf-schedule-imports](../../../../../dataset/cases/javascript/GS602-surf-schedule-imports)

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

## GS603

**Vidéo ou animation chargée sans action**

frontend · major · heuristic · Jusqu’à un transfert et décodage complet par visite

**Pourquoi** — L’autoplay démarre le chargement et le décodage audio/vidéo même sans intention. Un GIF de 5 Mo téléchargé à chaque visite représente 5 Go pour 1 000 visites sans cache.

**Correction** — Afficher une miniature et laisser le lecteur natif démarrer sur action. Utiliser une vidéo compressée à la place d’un GIF lourd et désactiver les animations décoratives pour mouvement réduit.

**Quand conserver le code** — Une borne d’exposition ou une démonstration contrôlée peut nécessiter un lancement automatique. Vérifier le besoin, l’audio et la disponibilité d’un contrôle pause.

**Références** — creedengo `GCI36` · RGESN 2024 `4.1` `5.3` `5.4` · 115 BP (RWEB) `RWEB_0099` `RWEB_0106`

**Cas de référence**

- [html/GS603-dune-briefing-video](../../../../../dataset/cases/html/GS603-dune-briefing-video)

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

## GS604

**Mutations DOM et mesures de layout entrelacées**

frontend · major · heuristic · Jusqu’à n recalculs synchrones → un par phase

**Pourquoi** — Écrire une propriété de géométrie invalide le layout puis lire `offsetWidth` peut forcer le navigateur à recalculer immédiatement. `innerHTML +=` reparcourt aussi le fragment croissant et peut recréer les nœuds.

**Correction** — Lire les dimensions en bloc puis appliquer les écritures. Lorsque le résultat dépend d’une écriture précédente, regrouper toutes ces écritures avant toutes les lectures. Insérer les nouveaux nœuds par lot.

**Quand conserver le code** — La dernière dimension peut dépendre de l’écriture précédente, ou les éléments peuvent être imbriqués. Vérifier la géométrie et les effets de rendu avant de réordonner.

**Références** — creedengo `GCI11` `GCI12` · 115 BP (RWEB) `RWEB_0044` `RWEB_0052` `RWEB_0057`

**Cas de référence**

- [javascript/GS604-gallery-dom-layout](../../../../../dataset/cases/javascript/GS604-gallery-dom-layout)
- [typescript/GS604-gallery-layout-model](../../../../../dataset/cases/typescript/GS604-gallery-layout-model)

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

## GS605

**Effet React réexécuté à chaque rendu**

frontend · major · heuristic · Rendu → effet → état → nouveau rendu

**Pourquoi** — Sans tableau de dépendances, React rejoue l’effet après chaque rendu validé. Si chaque réponse crée un nouvel état, une requête supplémentaire peut partir à chaque cycle.

**Correction** — Déclarer les valeurs réactives réellement utilisées et annuler les requêtes obsolètes. Calculer les valeurs dérivées pendant le rendu et mémoriser un calcul réellement coûteux si ses dépendances sont stables.

**Quand conserver le code** — Un effet qui doit synchroniser un système externe après chaque rendu est valide s’il ne relance pas le cycle. Strict Mode peut rejouer les effets en développement pour vérifier le nettoyage.

**Cas de référence**

- [javascript/GS605-room-exhibits-effect](../../../../../dataset/cases/javascript/GS605-room-exhibits-effect)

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

## GS606

**Polices web trop volumineuses**

frontend · major · heuristic · Dizaines de Ko par fichier, multipliées par variantes

**Pourquoi** — Chaque graisse et jeu de glyphes peut ajouter un transfert et du décodage. Une police bloquante retarde le texte ou entraîne un changement de métriques au swap.

**Correction** — Préférer une pile système ou servir quelques variantes WOFF2 et sous-ensembles réellement utiles. Prévoir des glyphes de repli et choisir `font-display` selon le rendu cible.

**Quand conserver le code** — Une police spécialisée peut être requise pour la lisibilité ou la couverture d’une langue. Un fichier variable peut dépasser la somme de deux variantes statiques utilisées.

**Références** — RGESN 2024 `4.8` · 115 BP (RWEB) `RWEB_0032` · Linters `@next/next/no-page-custom-font`

**Cas de référence**

- [html/GS606-visitor-guide-fonts](../../../../../dataset/cases/html/GS606-visitor-guide-fonts)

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

## GS607

**Événements haute fréquence traités sans régulation**

frontend · major · heuristic · Une action par événement → une action par rafale ou créneau

**Pourquoi** — Le scroll et la saisie peuvent produire des dizaines d’événements par seconde. Lancer une recherche à chaque frappe consomme réseau, CPU serveur et rendus, même si les résultats sont déjà périmés.

**Correction** — Débouncer les recherches, annuler les anciennes demandes et ignorer les réponses obsolètes. Limiter les mises à jour visuelles à une par frame et utiliser `passive` pour les événements annulables non bloqués.

**Quand conserver le code** — Un clavier instrument, un jeu ou une validation locale accessible peut demander chaque entrée. `passive` est inadapté quand le handler doit appeler `preventDefault`.

**Références** — RGESN 2024 `4.9` · 115 BP (RWEB) `RWEB_0014`

**Cas de référence**

- [javascript/GS607-coastal-search-input](../../../../../dataset/cases/javascript/GS607-coastal-search-input)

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

## GS609

**Scripts tiers chargés sans nécessité**

frontend · major · heuristic · Plusieurs origines, téléchargements et tâches longues par visite

**Pourquoi** — Chaque fournisseur peut ajouter DNS/TLS, scripts, cookies, requêtes secondaires et tâches du thread principal. Trois bundles de 100 Ko font déjà 300 Ko avant leurs sous-requêtes.

**Correction** — Inventorier usage et coût, retirer les doublons, charger les intégrations facultatives quand l’utilisateur les active et utiliser une alternative de mesure minimale si suffisante.

**Quand conserver le code** — Un service tiers indispensable au paiement ou à l’accessibilité peut être requis sur l’écran concerné. Mesurer sa chaîne de dépendances et préserver l’action de l’utilisateur.

**Références** — RGESN 2024 `6.1` `6.5` · 115 BP (RWEB) `RWEB_0111` · Linters `Lighthouse:third-party-summary`

**Cas de référence**

- [html/GS609-booking-trackers](../../../../../dataset/cases/html/GS609-booking-trackers)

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

## GS610

**Animation CSS continue ou coûteuse pour le layout**

frontend · major · heuristic · Jusqu’à 60 recalculs de layout par seconde sur écran 60 Hz

**Pourquoi** — Animer `left`, `width` ou `top` peut déclencher layout et peinture à chaque image. Une boucle décorative continue alors même que la page n’a plus de mise à jour utile.

**Correction** — Préférer `transform` ou `opacity`, déclencher sur une action et limiter la durée. Prévoir `prefers-reduced-motion` et mesurer peinture, calques et batterie.

**Quand conserver le code** — Une animation qui modifie la géométrie réelle du document peut nécessiter le layout. Même une animation compositée utilise GPU et mémoire, donc borner la boucle.

**Références** — creedengo `GCI29` · RGESN 2024 `4.1` · 115 BP (RWEB) `RWEB_0009` `RWEB_0052`

**Cas de référence**

- [css/GS610-cockpit-alert-animation](../../../../../dataset/cases/css/GS610-cockpit-alert-animation)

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

## GS611

**Assets lourds conservés ou distribués**

frontend · major · heuristic · Un asset de 2 Mo remplacé par 200 Ko économise environ 1,8 Mo par transfert froid

**Pourquoi** — Les originaux peuvent gonfler clone, artefact et réseau même s’ils sont rarement demandés. Une grande dimension peut dominer le coût de décodage malgré une compression correcte.

**Correction** — Définir un budget par usage, générer des tailles adaptées en WebP/AVIF et convertir les polices web en WOFF2. Garder les originaux hors du build déployé et vérifier qualité et licences.

**Quand conserver le code** — Le seuil de 200 Ko est heuristique. L’impression, un zoom ou des images d’archive peuvent nécessiter un original, exposé par une action dédiée.

**Références** — creedengo `GCI31` · RGESN 2024 `5.1` `5.2` `6.1` · 115 BP (RWEB) `RWEB_0032` `RWEB_0049` · Linters `Lighthouse:modern-image-formats` · Autres <https://developers.google.com/speed/webp>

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

## GS612

**Scripts bloquants ou packs CSS complets**

frontend · major · heuristic · Le transfert et l’exécution du script synchrone bloquent le parseur

**Pourquoi** — Un script classique dans le head suspend le parseur jusqu’au téléchargement et à l’exécution. Un pack d’icônes ou de styles complet augmente le transfert et le travail d’analyse CSS.

**Correction** — Utiliser `defer` pour les scripts ordonnés et `async` pour les scripts indépendants. Inclure les styles utiles ou quelques SVG et contrôler l’ordre d’initialisation.

**Quand conserver le code** — Un script inline très court qui prépare le thème avant affichage peut éviter un flash. Les modules sont différés par défaut et `async` ne conserve pas l’ordre.

**Références** — creedengo `GCI9` · RGESN 2024 `6.5` · 115 BP (RWEB) `RWEB_0015` `RWEB_0035` `RWEB_0053` · Linters `@next/next/no-sync-scripts` `Lighthouse:unused-css-rules`

**Cas de référence**

- [html/GS612-shelter-page-assets](../../../../../dataset/cases/html/GS612-shelter-page-assets)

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
