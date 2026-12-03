#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>

#include <regex>
#include <string>
#include <vector>

static std::vector<std::string> frame_data(std::size_t n) {
    std::vector<std::string> ids(n);
    for (std::size_t i = 0; i < n; ++i) ids[i] = (i % 7 ? "mesh_" : "camera-") + std::to_string(i);
    return ids;
}

static std::uint64_t execute(const std::vector<std::string>& ids) {
    std::uint64_t count = 0;
    for (const auto& id : ids) {
        const std::regex naming(R"rx(^mesh_[0-9]+$)rx");
        count += std::regex_match(id, naming);
    }
    return count;
}

static std::uint64_t digest(std::uint64_t count) { return count; }

int main(int argc, char **argv) {
    const auto n = argc > 1 ? std::strtoull(argv[1], nullptr, 10) : 19000;
    const auto input = frame_data(n);
    std::array<long long, 7> durations{};
    std::uint64_t checksum = 0;
    for (int run = 0; run < 10; ++run) {
        const auto start = std::chrono::steady_clock::now();
        const auto result = execute(input);
        const auto end = std::chrono::steady_clock::now();
        checksum += digest(result);
        if (run >= 3) durations[run - 3] = std::chrono::duration_cast<std::chrono::nanoseconds>(end - start).count();
    }
    std::sort(durations.begin(), durations.end());
    std::printf("checksum=%llx\nkernel_ns=%lld\n", static_cast<unsigned long long>(checksum), durations[3]);
}
