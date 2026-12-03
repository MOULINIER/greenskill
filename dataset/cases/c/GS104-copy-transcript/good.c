#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static unsigned long long write_transcript(const char *text, FILE *stream) {
    unsigned long long checksum = 0;
    const size_t length = strlen(text);
    for (size_t i = 0; i < length; ++i) {
        const unsigned char ch = text[i];
        if (fputc(ch, stream) == EOF) exit(2);
        checksum = checksum * 131 + ch;
    }
    if (fflush(stream) == EOF) exit(2);
    return checksum;
}

static int compare_ticks(const void *left, const void *right) {
    const clock_t a = *(const clock_t *)left;
    const clock_t b = *(const clock_t *)right;
    return (a > b) - (a < b);
}

int main(int argc, char **argv) {
    const size_t length = argc > 1 ? strtoul(argv[1], NULL, 10) : 64000;
    char *text = malloc(length + 1);
    FILE *stream = tmpfile();
    if (!text || !stream) return 2;
    for (size_t i = 0; i < length; ++i) text[i] = 'a' + i % 23;
    text[length] = '\0';
    clock_t ticks[7];
    unsigned long long checksum = 0;
    for (int run = 0; run < 10; ++run) {
        rewind(stream);
        const clock_t start = clock();
        checksum += write_transcript(text, stream);
        const clock_t elapsed = clock() - start;
        if (run >= 3) ticks[run - 3] = elapsed;
    }
    qsort(ticks, 7, sizeof *ticks, compare_ticks);
    printf("checksum=%llx\nkernel_ns=%.0f\n", checksum, ticks[3] * (1e9 / CLOCKS_PER_SEC));
    fclose(stream);
    free(text);
    return 0;
}
