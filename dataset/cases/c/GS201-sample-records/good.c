#include <stdio.h>

size_t count_labels(FILE *input) {
    unsigned char block[4096];
    size_t labels = 0, read;
    int in_label = 0;
    while ((read = fread(block, 1, sizeof block, input)) != 0) {
        for (size_t i = 0; i < read; ++i) {
            if (!block[i]) return labels;
            if (block[i] == '\n') in_label = 0;
            else if (!in_label) {
                ++labels;
                in_label = 1;
            }
        }
    }
    return labels;
}
