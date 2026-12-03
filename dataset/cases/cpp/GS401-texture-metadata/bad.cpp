#include <algorithm>
#include <httplib.h>
#include <string>
#include <vector>

std::size_t pull_sizes(httplib::Client& client, const std::vector<std::string>& paths) {
    std::size_t bytes = 0;
    std::ranges::for_each(paths, [&](const std::string& path) {
        if (auto result = client.Get(path); result && result->status == 200) {
            bytes += result->body.size();
        }
    });
    return bytes;
}
