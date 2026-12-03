#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>

#include <string>
#include <vector>

static std::vector<std::string> frame_data(std::size_t n) {
    std::vector<std::string> nodes(n);
    for (std::size_t i = 0; i < n; ++i) {
        nodes[i] = "resource_" + std::to_string(i) + "\n";
    }
    return nodes;
}

static std::string execute(const std::vector<std::string>& nodes) {
    std::string manifest;
    for (const auto& node : nodes) {
        manifest = manifest + node;
    }
    return manifest;
}

static std::uint64_t digest(const std::string& manifest) {
    std::uint64_t value = 0;
    for (auto c : manifest) value = value * 131 + static_cast<unsigned char>(c);
    return value;
}

int main(int argc, char **argv) {
    const auto n = argc > 1 ? std::strtoull(argv[1], nullptr, 10) : 10000;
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
