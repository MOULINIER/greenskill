#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <string>

static void export_sessions(std::ofstream& file, std::size_t count) {
    for (std::size_t session = 0; session < count; ++session) {
        file << session << '\t' << (session * 17 % 31) << std::endl;
    }
    file.close();
    if (!file) std::exit(2);
}

int main(int argc, char **argv) {
    const auto count = argc > 1 ? std::strtoull(argv[1], nullptr, 10) : 64000;
    const auto stamp = std::chrono::steady_clock::now().time_since_epoch().count();
    const auto path = std::filesystem::temp_directory_path() / ("sessions-" + std::to_string(stamp));
    if (!std::filesystem::create_directory(path)) return 2;
    const auto file_path = path / "sessions.tsv";
    std::array<long long, 7> durations{};
    unsigned long long checksum = 0;
    for (int run = 0; run < 10; ++run) {
        std::ofstream output(file_path, std::ios::binary);
        const auto start = std::chrono::steady_clock::now();
        export_sessions(output, count);
        const auto elapsed = std::chrono::steady_clock::now() - start;
        if (run >= 3) {
            durations[run - 3] = std::chrono::duration_cast<std::chrono::nanoseconds>(elapsed).count();
        }
        std::ifstream input(file_path, std::ios::binary);
        if (!input) return 2;
        for (int ch; (ch = input.get()) != EOF;) checksum = checksum * 131 + unsigned(ch);
        if (!input.eof()) return 2;
    }
    std::filesystem::remove(file_path);
    std::filesystem::remove(path);
    std::sort(durations.begin(), durations.end());
    std::printf("checksum=%llx\nkernel_ns=%lld\n", checksum, durations[3]);
}
