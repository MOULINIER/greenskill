# Corrections GreenSkill : c

Fiche chargée à l'étape 5 (correction avec preuve) pour le C. Une correction minimale à la fois, comportement identique, gain mesuré.

## Corrections idiomatiques

| Motif coûteux | Avant | Après |
|---|---|---|
| `strlen` dans la condition de boucle (O(n²)) | `for (size_t i = 0; i < strlen(s); i++)` | `size_t n = strlen(s);`<br>`for (size_t i = 0; i < n; i++)` (ou `for (; *p; p++)`) |
| `malloc`/`free` par élément | `for (...) { Item *t = malloc(sizeof *t); use(t); free(t); }` | Un tampon hors boucle (pile si taille bornée, sinon un seul `malloc`), ou arène/pool pour les durées de vie communes |
| `realloc` croissance de +1 | `buf = realloc(buf, (n + 1) * sizeof *buf);` | Croissance géométrique : `if (n == cap) { cap = cap ? cap * 2 : 16; buf = realloc(buf, cap * sizeof *buf); }` (toujours tester le retour) |
| `printf`/`fprintf` par élément, E/S non tamponnée | `for (...) fprintf(f, "%d\n", v[i]);` avec `setvbuf(f, NULL, _IONBF, 0)` | `setvbuf(f, NULL, _IOFBF, 1 << 16);` puis un seul `fflush`/`fclose` ; ou formater dans un tampon et un seul `fwrite` |
| `fopen` par élément | `for (...) { FILE *f = fopen(p, "a"); fputs(l, f); fclose(f); }` | Ouvrir une fois avant la boucle, fermer après |
| Recherche linéaire répétée | `for (a) for (b) if (a[i] == b[j]) ...` | Trier `b` une fois puis `bsearch` (O(n log n)), ou table de hachage si beaucoup de requêtes |
| Struct volumineuse passée par valeur | `double score(Matrix m);` | `double score(const Matrix *m);` |
| Attente active / sondage `usleep` | `while (!flag) usleep(1000);` | `pthread_cond_wait` / `sem_wait` / `poll()` / `epoll_wait` avec timeout adapté |

Exemple tri + recherche :

```c
/* avant : O(n*m) */
for (size_t i = 0; i < n; i++)
    for (size_t j = 0; j < m; j++)
        if (a[i] == b[j]) emit(a[i]);

/* apres : O(m log m + n log m) */
qsort(b, m, sizeof *b, cmp_int);
for (size_t i = 0; i < n; i++)
    if (bsearch(&a[i], b, m, sizeof *b, cmp_int)) emit(a[i]);
```

## Quand NE PAS corriger

- Le compilateur hisse déjà `strlen` d'une chaîne qu'il prouve invariante en `-O2`. Ne corriger que si le corps de boucle écrit dans la chaîne ou appelle une fonction opaque (vérifier par mesure ou en lisant l'assembleur).
- Chemin froid (initialisation, parsing de config, erreurs) : la lisibilité prime.
- `malloc` rare et de longue durée de vie : pas d'arène pour un seul bloc.
- Petit `n` (quelques dizaines d'éléments) : une recherche linéaire bat souvent `bsearch` ou un hash (cache, pas d'allocation).
- Struct de 16 octets ou moins : le passage par valeur tient en registres, passer un pointeur peut empirer l'alias analysis.
- `usleep` volontaire pour du débit limité (rate limiting) ou attente d'un matériel sans événement disponible.
- Ne jamais retirer un `fflush` nécessaire à la sémantique (journal avant crash, sortie interactive, avant `fork`).

## Vérifier et mesurer

- Compiler en release comme en prod : `-O2` (ou `-O3`), éventuellement `-flto`. Mesurer toujours le même binaire de prod avant/après, jamais un build `-O0`.
- Temps et énergie : `hyperfine --warmup 3 './prog in.dat'` ; `perf stat -e task-clock,cycles,instructions,cache-misses ./prog` (et `-e power/energy-pkg/` si disponible, via RAPL).
- Profil CPU : `perf record -g ./prog && perf report`.
- Mémoire : `valgrind --tool=massif ./prog` puis `ms_print`, ou `heaptrack ./prog` pour compter les allocations par site.
- E/S : `strace -c -f ./prog` (nombre d'appels `write`/`openat` avant/après).
- Garder le comportement : compiler et tester avec `-fsanitize=address,undefined` (et `thread` pour les corrections de concurrence) ; comparer la sortie octet par octet avec `cmp`.
- Une correction de mémoire (`realloc`, arène) doit passer valgrind sans fuite ni lecture invalide.
