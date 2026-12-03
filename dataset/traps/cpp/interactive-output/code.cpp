#include <iostream>
#include <string>

void askForLabels(int count) {
    for (int i = 0; i < count; ++i) {
        std::cout << "Label " << i << '?' << std::endl;
        std::string label;
        if (!std::getline(std::cin, label)) break;
    }
}
