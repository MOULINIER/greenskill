#include <curl/curl.h>
#include <stddef.h>

CURLcode fetch_exhibits(CURL *client, const char *const *urls, size_t count) {
    for (size_t i = 0; i < count; ++i) {
        curl_easy_setopt(client, CURLOPT_URL, urls[i]);
        CURLcode status = curl_easy_perform(client);
        if (status != CURLE_OK) return status;
    }
    return CURLE_OK;
}
