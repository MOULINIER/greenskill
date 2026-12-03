#include <sqlite3.h>
#include <vector>

int count_assets(sqlite3_stmt* statement, const std::vector<int>& ids) {
    int result = 0;
    for (int id : ids) {
        sqlite3_bind_int(statement, 1, id);
        result += sqlite3_step(statement) == SQLITE_ROW;
        sqlite3_reset(statement);
    }
    return result;
}
