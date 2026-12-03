#include <sqlite3.h>
#include <stddef.h>

void load_notices(sqlite3 *db, const char *section_query,
                  int (*visit)(void *, int, char **, char **), void *context) {
    sqlite3_exec(db, section_query, visit, context, NULL);
}
