#include <fstream>
#include <string>

std::size_t count_nodes(std::ifstream& input) {
    std::size_t nodes = 0;
    for (std::string line; std::getline(input, line);) {
        nodes += line.starts_with("node ");
    }
    return nodes;
}
