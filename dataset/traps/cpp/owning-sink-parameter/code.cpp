#include <utility>
#include <vector>

struct AssetBatch {
    std::vector<int> ids;

    void replace(std::vector<int> values) {
        ids = std::move(values);
    }
};
