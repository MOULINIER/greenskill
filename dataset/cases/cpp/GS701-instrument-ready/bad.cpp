#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <thread>

using namespace std::chrono_literals;

static unsigned int calibrate() {
    std::atomic<bool> ready{false};
    unsigned int calibration = 0;
    std::thread instrument([&] {
        std::this_thread::sleep_for(500us);
        calibration = 271;
        ready.store(true, std::memory_order_release);
        ready.notify_one();
    });
    while (!ready.load(std::memory_order_acquire)) {}
    instrument.join();
    return calibration;
}

int main(int argc, char **argv) {
    const auto n = argc > 1 ? std::strtoull(argv[1], nullptr, 10) : 120;
    std::array<long long, 7> durations{};
    unsigned long long checksum = 0;
    for (int run = 0; run < 10; ++run) {
        const auto start = std::chrono::steady_clock::now();
        for (std::size_t sample = 0; sample < n; ++sample) checksum += calibrate();
        const auto elapsed = std::chrono::steady_clock::now() - start;
        if (run >= 3) {
            durations[run - 3] = std::chrono::duration_cast<std::chrono::nanoseconds>(elapsed).count();
        }
    }
    std::sort(durations.begin(), durations.end());
    std::printf("checksum=%llx\nkernel_ns=%lld\n", checksum, durations[3]);
}
