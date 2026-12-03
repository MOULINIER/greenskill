#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>

#include <unordered_set>
#include <vector>

struct RenderList {
    std::vector<int> visible;
    std::vector<int> loaded;
};

static RenderList frame_data(std::size_t n) {
    RenderList frame{std::vector<int>(n), std::vector<int>(2048)};
    for (std::size_t i = 0; i < n; ++i) frame.visible[i] = static_cast<int>((i * 47) % 8192);
    for (std::size_t i = 0; i < frame.loaded.size(); ++i) frame.loaded[i] = static_cast<int>(3 * i);
    return frame;
}

static std::uint64_t execute(const RenderList& frame) {
    const auto& loaded = frame.loaded;
    const auto& visible = frame.visible;
    std::uint64_t count = 0;
    const std::unordered_set<int> indices(loaded.begin(), loaded.end());
    for (int mesh : visible) {
        count += indices.contains(mesh);
    }
    return count;
}

static std::uint64_t digest(std::uint64_t count) { return count; }

int main(int argc, char **argv) {
    const auto n = argc > 1 ? std::strtoull(argv[1], nullptr, 10) : 60000;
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
