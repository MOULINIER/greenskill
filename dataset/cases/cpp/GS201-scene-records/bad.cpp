#include <fstream>
#include <iterator>
#include <sstream>
#include <string>

std::size_t count_nodes(std::ifstream& input) {
    std::string scene{std::istreambuf_iterator<char>(input), std::istreambuf_iterator<char>()};
    std::istringstream records(scene);
    std::size_t nodes = 0;
    for (std::string line; std::getline(records, line);) {
        nodes += line.starts_with("node ");
    }
    return nodes;
}
