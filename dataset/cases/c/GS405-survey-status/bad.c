#define _POSIX_C_SOURCE 200809L
#include <curl/curl.h>
#include <time.h>

void monitor_survey(CURL *client, const volatile int *running) {
    do {
        if (curl_easy_perform(client) != CURLE_OK) break;
        nanosleep(&(struct timespec){0, 100000000}, NULL);
    } while (*running);
}
