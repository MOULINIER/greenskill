#include <stdio.h>

size_t consume(const char *path) {
    FILE *stream = fopen(path, "rb");
    if (!stream) return 0;
    unsigned char block[4096];
    size_t used, total = 0;
    while ((used = fread(block, 1, sizeof block, stream)) != 0) {
        total += used;
    }
    fclose(stream);
    return total;
}
