#include <curl/curl.h>

CURLcode fetch_exhibits(CURL *client, const char *batch_url) {
    curl_easy_setopt(client, CURLOPT_URL, batch_url);
    return curl_easy_perform(client);
}
