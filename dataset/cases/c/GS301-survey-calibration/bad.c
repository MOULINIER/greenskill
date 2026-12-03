#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static uint64_t clock_ns(void) {
    struct timespec ts;
    timespec_get(&ts, TIME_UTC);
    return UINT64_C(1000000000) * (uint64_t)ts.tv_sec + (uint64_t)ts.tv_nsec;
}

static int compare_times(const void *left, const void *right) {
    uint64_t a = *(const uint64_t *)left;
    uint64_t b = *(const uint64_t *)right;
    return (a > b) - (a < b);
}

static uint64_t survey_total(const char *path, size_t n) {
    uint64_t sum = 0;
    unsigned calibration;
    for (size_t i = 0; i < n; ++i) {
        FILE *input = fopen(path, "rb");
        if (!input) exit(1);
        if (fread(&calibration, sizeof calibration, 1, input) != 1 || fclose(input)) exit(1);
        sum += (i % 997) * calibration;
    }
    return sum;
}

int main(int argc, char **argv) {
    size_t n = argc > 1 ? strtoul(argv[1], NULL, 10) : 20000;
    size_t capacity = strlen(argv[0]) + sizeof ".calibration";
    char *path = malloc(capacity);
    if (!path) return 1;
    snprintf(path, capacity, "%s.calibration", argv[0]);
    unsigned calibration = 17;
    FILE *fixture = fopen(path, "wb");
    if (!fixture) return 1;
    if (fwrite(&calibration, sizeof calibration, 1, fixture) != 1 || fclose(fixture)) return 1;
    uint64_t durations[7], checksum = 0;
    for (size_t run = 0; run < 10; ++run) {
        uint64_t start = clock_ns();
        checksum += survey_total(path, n);
        if (run >= 3) durations[run - 3] = clock_ns() - start;
    }
    qsort(durations, 7, sizeof(*durations), compare_times);
    printf("checksum=%" PRIx64 "\nkernel_ns=%" PRIu64 "\n", checksum, durations[3]);
    remove(path);
    free(path);
}
