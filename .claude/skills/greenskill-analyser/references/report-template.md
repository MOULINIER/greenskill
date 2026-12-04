# Modèle de rapport GreenSkill

Rapport en français, concis (≤ 60 lignes hors tableaux). Pas de gain sans preuve : chaque chiffre vient
de `greenbench` ou d'un compteur ; sinon « non mesuré ». Remplacer les `<…>`.

```markdown
## Rapport GreenSkill - <portée analysée>

**Score éco-conception** : <grade avant> (<valeur avant>) → <grade après> (<valeur après>) (ou « score non représentatif (couverture <X> %) » si couverture < 50 %)
· Couverture scanner : <X> % (<supported>/<total> LOC de code ; lister les langages non couverts le cas échéant)
· <n> findings scanner, <m> constats revue IA · <k> corrigés · <j> écartés
· Non-régression : <tests | scénario | snapshot greenbench | relecture> - <OK / détails>

### Corrections appliquées
| # | Problème | Règle | Emplacement | Correction | Gain mesuré |
|---|---|---|---|---|---|
| 1 | Requête SQL par exposition dans la boucle (N+1) | GS501 | `src/db.js:42` | 1 requête `IN (…)` + index en mémoire | requêtes SQL 201 → 2 ; temps ÷ 6,3 (N = 200) |
| 2 | Concaténation de chaînes en boucle | GS101 | `src/export.py:18` | `"".join(...)` | CPU ÷ 1,7 (N = 20 000) ; ≈ 0,03 J/appel (estimation ±50 %) |
| 3 | Images sans lazy-loading | GS601 | `public/index.html:30` | `loading="lazy"` + dimensions | non mesuré (vérifié par relecture) |

### Recommandations non appliquées (accord requis)
| Problème | Règle | Emplacement | Proposition | Impact attendu |
|---|---|---|---|---|
| Polling toutes les 2 s du tableau de bord | GS405 | `public/app.js:12` | SSE ou ETag + 304, pause onglet caché | ~95 % de requêtes en moins (estimation) |

### Écartés volontairement
| Finding | Emplacement | Raison |
|---|---|---|
| GS102 | `src/menu.py:8` | liste de 4 éléments constants : gain nul, lisibilité meilleure |

### Méthode
greenscan <version> (statique, <durée> ms) → revue IA ciblée (<n> zones lues) → corrections une à une avec
oracle → re-scan `--baseline` (0 nouveau finding) → mesure greenbench (médiane de <r> exécutions, ratio
avant/après ; énergie et CO₂ = estimations ±50 %, intensité carbone FR).
```

Variantes :
- **Audit seul** : pas de colonne « Gain mesuré » ; remplacer « Corrections appliquées » par
  « Problèmes détectés (par priorité) » avec une colonne « Correction proposée » et un effort (S/M/L).
  Numéroter les problèmes (colonne « # »). Si déclenché sans argument, préciser en tête que le mode audit
  seul s'applique par défaut (aucun fichier modifié). Le message se termine **toujours** par la question
  de l'étape 7 de SKILL.md (« **Voulez-vous que j'applique les corrections ?** » + « oui » ou numéros),
  seule, sans rien après.
- **Revue de diff/PR** : en tête « Delta de score : <avant> → <après> », puis seulement les **nouveaux**
  findings introduits par le diff (`--baseline`) ; signaler aussi ceux que le diff supprime.
