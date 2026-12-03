#include <chrono>
#include <cpr/cpr.h>
#include <thread>

void wait_for_render(const cpr::Url& status) {
    for (;;) {
        if (cpr::Get(status).text == "done") return;
        std::this_thread::sleep_for(std::chrono::milliseconds(200));
    }
}
