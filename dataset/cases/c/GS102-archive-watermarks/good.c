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

static uint64_t scan_watermarks(const char *archive, char (*codes)[3], size_t n) {
    uint64_t found = 0;
    unsigned char adjacent[256][256] = {{0}};
    for (size_t j = 0; archive[j] && archive[j + 1]; ++j) {
        adjacent[(unsigned char)archive[j]][(unsigned char)archive[j + 1]] = 1;
    }
    for (size_t i = 0; i < n; ++i) {
        found += adjacent[(unsigned char)codes[i][0]][(unsigned char)codes[i][1]];
    }
    return found;
}

int main(int argc, char **argv) {
    size_t n = argc > 1 ? strtoul(argv[1], NULL, 10) : 48000;
    char archive[16385];
    char (*codes)[3] = calloc(n ? n : 1, sizeof(*codes));
    if (!codes) return 1;
    for (size_t i = 0; i + 1 < sizeof archive; ++i) {
        archive[i] = (char)('A' + (i * 13 + i / 47) % 18);
    }
    archive[sizeof archive - 1] = '\0';
    for (size_t i = 0; i < n; ++i) {
        codes[i][0] = (char)('A' + (i * 19 + i / 13) % 26);
        codes[i][1] = (char)('A' + (i * 17 + i / 23) % 26);
    }
    uint64_t durations[7], checksum = 0;
    for (size_t run = 0; run < 10; ++run) {
        uint64_t start = clock_ns();
        checksum += scan_watermarks(archive, codes, n);
        if (run >= 3) durations[run - 3] = clock_ns() - start;
    }
    qsort(durations, 7, sizeof(*durations), compare_times);
    printf("checksum=%" PRIx64 "\nkernel_ns=%" PRIu64 "\n", checksum, durations[3]);
    free(codes);
}
