#include <vector>

std::vector<int> visible(const std::vector<int>& scenes) {
    std::vector<int> out;
    for (int scene : scenes)
        if (scene > 0) out.push_back(scene);
    return out;
}
