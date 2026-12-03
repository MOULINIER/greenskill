#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>

struct Vertex {
    std::uint32_t position[3];
    std::uint32_t color;
};

static std::size_t mesh_size(const std::vector<Vertex>& vertices) {
    return vertices.size();
}

static std::vector<Vertex> prepare(std::size_t n) {
    return std::vector<Vertex>(n, {{6, 12, 4}, 0xffc080});
}

static std::size_t execute(const std::vector<Vertex>& input) {
    auto (*volatile inspect)(const std::vector<Vertex>&) -> std::size_t = mesh_size;
    std::size_t total = 0;
    for (int slice = 0; slice < 512; ++slice) {
        total += inspect(input);
    }
    return total;
}

int main(int argc, char **argv) {
    const auto n = argc > 1 ? std::strtoull(argv[1], nullptr, 10) : 16000;
    const auto input = prepare(n);
    std::array<long long, 7> durations{};
    unsigned long long checksum = 0;
    for (int run = 0; run < 10; ++run) {
        const auto start = std::chrono::steady_clock::now();
        checksum += execute(input);
        const auto elapsed = std::chrono::steady_clock::now() - start;
        if (run >= 3) {
            durations[run - 3] = std::chrono::duration_cast<std::chrono::nanoseconds>(elapsed).count();
        }
    }
    std::sort(durations.begin(), durations.end());
    std::printf("checksum=%llx\nkernel_ns=%lld\n", checksum, durations[3]);
}
