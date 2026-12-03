#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>

#include <vector>

struct Vertex {
    std::array<std::uint32_t, 4> lanes;
};

static std::vector<Vertex> frame_data(std::size_t n) {
    std::vector<Vertex> vertices(n);
    for (std::size_t i = 0; i < n; ++i) {
        auto x = static_cast<std::uint32_t>(i);
        vertices[i] = {{x, x & 511, x ^ 93, x * 7}};
    }
    return vertices;
}

static std::vector<Vertex> execute(const std::vector<Vertex>& vertices) {
    std::vector<Vertex> transformed;
    transformed.reserve(vertices.size());
    for (const auto& vertex : vertices) {
        auto copy = vertex;
        copy.lanes[2] ^= copy.lanes[1];
        transformed.push_back(copy);
    }
    return transformed;
}

static std::uint64_t digest(const std::vector<Vertex>& vertices) {
    std::uint64_t value = 0;
    for (const auto& vertex : vertices) value = value * 131 + vertex.lanes[2];
    return value;
}

int main(int argc, char **argv) {
    const auto n = argc > 1 ? std::strtoull(argv[1], nullptr, 10) : 1200000;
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
