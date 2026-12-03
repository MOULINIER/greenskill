#include <ostream>
#include <string>
#include <vector>

void exportLabels(const std::vector<std::string>& labels, std::ostream& out) {
    for (auto label : labels) {
        if (label.empty()) label = "untitled";
        out << label << '\n';
    }
}
