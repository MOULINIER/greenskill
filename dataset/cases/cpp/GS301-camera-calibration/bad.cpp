#include <fstream>
#include <string>
#include <vector>

float camera_total(const std::vector<float>& readings, const std::string& path) {
    float sum = 0;
    for (float reading : readings) {
        std::ifstream config{path};
        float calibration = 0;
        if (!(config >> calibration)) return 0;
        sum += reading * calibration;
    }
    return sum;
}
