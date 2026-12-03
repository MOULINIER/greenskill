Je termine : les erreurs `tsc` viennent de dépendances non installées (`react` introuvable), donc elles ne sont pas liées à mes changements. Je rédige le rapport.

## Rapport GreenSkill

**Score : C 63,1 → C 69,7** (14 findings → 11 restants, 0 nouveau).

| Problème | Règle | Fichier:ligne | Correction | Gain |
|---|---|---|---|---|
| `.includes()` dans une boucle (×2) | GS102 | `PassportBadge.tsx:13,17` | `Set` construit une fois par appel, puis `.has()` | non mesuré |
| `.includes()` dans une boucle | GS102 | `useDiscovery.ts:27` | `Set` de `previous.seen` | non mesuré |

Le comportement fonctionnel est inchangé : même résultat, seule la structure de recherche change.

**Vérification :** le re-scan confirme que les 3 findings ont disparu. `tsc --noEmit` n'a pas pu servir d'oracle, car `react` est introuvable et le projet n'a pas ses dépendances installées. Je n'ai pas exécuté de tests.

**Gain réel : faible.** Le nombre d'expositions est petit et borné, donc le passage de O(n·m) à O(n+m) ne change presque rien à l'exécution. Je n'ai pas mesuré, donc je n'avance aucun chiffre.

**Laissé volontairement :**
- **GS607, keydown (`PassportBadge.tsx:88`)** : faux positif. Le listener n'existe que quand le panneau est ouvert et ne fait rien d'autre que tester `Escape`.
- **GS610, animations `filter`/`box-shadow` (`effects.css:271-280`, `371`)** : ce sont des animations ponctuelles de 1 s, déclenchées à la découverte d'une exposition, avec `prefers-reduced-motion` déjà respecté. Les remplacer changerait l'effet visuel de la « reprise de vie ».
- **GS611, images lourdes** : `accueil.webp` (651 Ko), `polio-afrique.webp` (510 Ko) et `ingenuity.webp` (356 Ko) sont déjà en WebP. Les alléger demande de les redimensionner ou de les recompresser, ce qui change le rendu visible. Je recommande de le faire à la taille réellement affichée, avec ton accord.

Aucun commit n'a été fait.