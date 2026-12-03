#include <regex>
#include <string>
#include <unordered_map>
#include <vector>

std::string describe(const std::vector<std::string>& names,
                     const std::unordered_map<std::string, int>& instances) {
    std::string output;
    std::vector<int> counts;
    counts.reserve(names.size());
    for (const auto& name : names) {
        static const std::regex mesh(R"mesh(^mesh_[0-9]+$)mesh");
        const auto pos = instances.find(name);
        if (pos != instances.end() && std::regex_match(name, mesh)) {
            output += name;
            counts.push_back(pos->second);
        }
    }
    output += std::to_string(counts.size());
    return output;
}
