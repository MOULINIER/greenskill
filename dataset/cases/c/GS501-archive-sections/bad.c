#include <sqlite3.h>
#include <stddef.h>

void load_notices(sqlite3 *db, const char *const *queries, size_t count,
                  int (*visit)(void *, int, char **, char **), void *context) {
    for (size_t i = 0; i < count; ++i) {
        if (sqlite3_exec(db, queries[i], visit, context, NULL) != SQLITE_OK) return;
    }
}
