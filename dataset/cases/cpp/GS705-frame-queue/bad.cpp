#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <future>
#include <thread>

using namespace std::chrono_literals;

// A standard-library model with two frame slots and simulated preparation and device latency.
using FrameQueue = std::array<std::future<unsigned long long>, 2>;

static void vkQueueWaitIdle(FrameQueue& queue) {
    for (auto& frame : queue) {
        if (frame.valid()) frame.wait();
    }
}

static FrameQueue::value_type submit(unsigned long long frame) {
    return std::async(std::launch::async, [frame] {
        std::this_thread::sleep_for(300us);
        return (frame + 1) * 131;
    });
}

static unsigned long long execute(std::size_t frames) {
    FrameQueue queue;
    unsigned long long checksum = 0;
    for (std::size_t i = 0; i < frames; ++i) {
        auto& slot = queue[i % queue.size()];
        if (slot.valid()) checksum += slot.get();
        std::this_thread::sleep_for(300us);
        slot = submit(i);
        vkQueueWaitIdle(queue);
    }
    for (auto& slot : queue) {
        if (slot.valid()) checksum += slot.get();
    }
    return checksum;
}

static std::size_t prepare(std::size_t frames) {
    return frames;
}

int main(int argc, char **argv) {
    const auto n = argc > 1 ? std::strtoull(argv[1], nullptr, 10) : 160;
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
