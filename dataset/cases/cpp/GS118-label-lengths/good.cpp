#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

static std::size_t execute(const std::vector<std::string>& labels) {
    std::size_t characters = 0;
    for (const auto& label : labels) {
        characters += label.size();
    }
    return characters;
}

static std::vector<std::string> prepare(std::size_t n) {
    std::vector<std::string> labels(n);
    for (std::size_t i = 0; i < n; ++i) {
        labels[i].assign(168 + i % 61, char('a' + i % 23));
    }
    return labels;
}

int main(int argc, char **argv) {
    const auto n = argc > 1 ? std::strtoull(argv[1], nullptr, 10) : 48000;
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
