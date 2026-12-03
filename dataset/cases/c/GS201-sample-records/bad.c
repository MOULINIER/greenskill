#include <stdio.h>
#include <stdlib.h>
#include <string.h>

size_t count_labels(FILE *input) {
    if (fseek(input, 0, SEEK_END)) return 0;
    long length = ftell(input);
    if (length < 0) return 0;
    rewind(input);
    char *data = malloc((size_t)length + 1);
    if (!data) return 0;
    size_t read = fread(data, 1, (size_t)length, input);
    data[read] = '\0';
    size_t labels = 0;
    for (char *word = strtok(data, "\n"); word; word = strtok(NULL, "\n")) {
        ++labels;
    }
    free(data);
    return labels;
}
