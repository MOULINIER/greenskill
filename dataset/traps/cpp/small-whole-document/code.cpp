#include <fstream>
#include <iterator>
#include <string>

int parsePalette(const std::string& document);

int loadPalette(std::ifstream& input) {
    const std::string document{std::istreambuf_iterator<char>(input), std::istreambuf_iterator<char>()};
    return parsePalette(document);
}
