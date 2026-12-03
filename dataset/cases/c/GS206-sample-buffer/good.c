#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static void collect(size_t n, uint32_t **ticks, uint32_t **values) {
    uint32_t *timestamps = NULL;
    uint32_t *samples = NULL;
    size_t capacity = 0;
    for (size_t count = 0; count < n; ++count) {
        if (count == capacity) {
            if (capacity > SIZE_MAX / 2 / sizeof *timestamps) exit(2);
            capacity = capacity ? 2 * capacity : 16;
            uint32_t *next_ticks = realloc(timestamps, capacity * sizeof *timestamps);
            if (!next_ticks) exit(2);
            timestamps = next_ticks;
            uint32_t *next_values = realloc(samples, capacity * sizeof *samples);
            if (!next_values) exit(2);
            samples = next_values;
        }
        timestamps[count] = (uint32_t)(count * 17);
        samples[count] = (uint32_t)((count * 13 + 19) % 65521);
    }
    *ticks = timestamps;
    *values = samples;
}

static int compare_ticks(const void *left, const void *right) {
    const clock_t a = *(const clock_t *)left;
    const clock_t b = *(const clock_t *)right;
    return (a > b) - (a < b);
}

int main(int argc, char **argv) {
    const size_t n = argc > 1 ? strtoul(argv[1], NULL, 10) : 260000;
    if (n > SIZE_MAX / sizeof(uint32_t)) return 2;
    clock_t durations[7];
    unsigned long long checksum = 0;
    for (int run = 0; run < 10; ++run) {
        uint32_t *ticks, *values;
        const clock_t start = clock();
        collect(n, &ticks, &values);
        const clock_t elapsed = clock() - start;
        if (run >= 3) durations[run - 3] = elapsed;
        for (size_t i = 0; i < n; ++i) {
            checksum = (checksum * 131 + ticks[i]) * 131 + values[i];
        }
        free(values);
        free(ticks);
    }
    qsort(durations, 7, sizeof *durations, compare_ticks);
    printf("checksum=%llx\nkernel_ns=%.0f\n", checksum, durations[3] * (1e9 / CLOCKS_PER_SEC));
    return 0;
}
