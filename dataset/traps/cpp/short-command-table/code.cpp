#include <algorithm>
#include <array>
#include <string_view>
#include <vector>

namespace {
constexpr std::array tags{"clear", "list", "quit"};
}

int parse(const std::vector<std::string_view>& tokens) {
    constexpr std::array<std::string_view, 4> commands{"load", "read", "show", "save"};
    int result = 0;
    for (const auto& token : tokens) {
        result += std::find(commands.begin(), commands.end(), token) - commands.begin();
        result += std::ranges::find(tags, token) - tags.begin();
    }
    return result;
}
