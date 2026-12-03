#include <sqlite3.h>

int count_assets(sqlite3_stmt* batch) {
    int result = 0;
    while (sqlite3_step(batch) == SQLITE_ROW) {
        ++result;
    }
    return result;
}
