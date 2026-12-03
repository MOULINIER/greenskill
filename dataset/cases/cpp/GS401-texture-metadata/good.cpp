#include <httplib.h>
#include <string>

std::size_t pull_sizes(httplib::Client& client, const std::string& batch_path) {
    if (auto result = client.Get(batch_path); result && result->status == 200) {
        return result->body.size();
    }
    return 0;
}
