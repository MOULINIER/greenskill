#include <fstream>
#include <string>
#include <vector>

float camera_total(const std::vector<float>& readings, const std::string& path) {
    std::ifstream config{path};
    float calibration = 0;
    if (!(config >> calibration)) return 0;
    float sum = 0;
    for (float reading : readings) {
        sum += reading * calibration;
    }
    return sum;
}
