#include <stddef.h>
#include <string.h>

size_t truncate_at_first_tab(char *text) {
    size_t i = 0;
    while (i < strlen(text)) {
        if (text[i] == '\t') text[i] = '\0';
        ++i;
    }
    return i;
}
