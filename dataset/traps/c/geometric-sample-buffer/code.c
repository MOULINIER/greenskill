#include <stdint.h>
#include <stdlib.h>

int *collect(size_t n) {
    int *samples = NULL;
    size_t capacity = 0;
    for (size_t count = 0; count < n; ++count) {
        if (count == capacity) {
            if (capacity > SIZE_MAX / 2 / sizeof *samples) { free(samples); return NULL; }
            capacity = capacity ? capacity * 2 : 16;
            int *grown = realloc(samples, capacity * sizeof *samples);
            if (!grown) { free(samples); return NULL; }
            samples = grown;
        }
        samples[count] = 0;
    }
    return samples;
}
