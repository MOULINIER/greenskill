#include <atomic>

bool tryAcquire(std::atomic<bool>& ready) {
    int retry = 0;
    while (!ready.load(std::memory_order_relaxed) && ++retry < 16) {}
    return ready.load(std::memory_order_acquire);
}
