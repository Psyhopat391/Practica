#include <string>
#include <limits>
#include "Graph.h"
#define NOMINMAX
#include <windows.h>

void clearInput() {
    std::cin.clear();
    std::cin.ignore(std::numeric_limits<std::streamsize>::max(), '\n');
}

int main() {
    SetConsoleCP(1251);
    SetConsoleOutputCP(1251);
    setlocale(LC_ALL, "Russian");

    Graph gr;

    std::cout << "=== Создание ориентированного графа ===\n";
    std::cout << "Ввод вершин и исходящих рёбер.\n";
    std::cout << "Для завершения ввода вершин введите -1\n\n";

    bool mode;
    std::cout << "  Режим работы: ";
    if (!(std::cin >> mode)) {
        clearInput();
        std::cerr << "  Ошибка: режим работы принимается как true или false\n";
    }
    gr.setUseIntensityMode(mode); // false = вводим машины/час, true = готовый коэффициент

    while (true) {
        int num;
        std::cout << "Номер вершины (или -1 для завершения): ";
        if (!(std::cin >> num)) {
            clearInput();
            std::cerr << "Ошибка: нужно целое число\n\n";
            continue;
        }

        if (num == -1) break;

        try {
            gr.addVertex(num);

            std::cout << "  Ввод рёбер из вершины " << num
                << " (номер соседа и вес). Для окончания введите -1\n";

            while (true) {
                int to;
                std::cout << "  Номер соседней вершины (-1 — конец): ";
                if (!(std::cin >> to)) {
                    clearInput();
                    std::cerr << "  Ошибка ввода\n";
                    continue;
                }
                if (to == -1) break;

                double weight;
                std::cout << "  Вес ребра: ";
                if (!(std::cin >> weight)) {
                    clearInput();
                    std::cerr << "  Ошибка: вес должен быть числом\n";
                    continue;
                }
                int roadType;
                std::cout << "  Статус дороги: ";
                if (!(std::cin >> roadType)) {
                    clearInput();
                    std::cerr << "  Ошибка: статус дороги принимается как целое число\n";
                    continue;
                }
                try {
                    gr.addEdge(num, to, weight, roadType);
                }
                catch (const std::exception& e) {
                    std::cerr << "  Ошибка: " << e.what() << "\n";
                }
            }
        }
        catch (const std::exception& e) {
            std::cerr << "Ошибка: " << e.what() << "\n\n";
        }
    }

    //Выводим граф
    try {
        gr.sorted();
        gr.print();
    }
    catch (const std::exception& e) {
        std::cerr << "Не удалось создать граф: " << e.what() << "\n";
        return 1;
    }
    std::cout << "\n";
    auto edd = gr.assignStatuses();
    std::cout << "\n===== Статусы дорог =====\n";
    for (const auto& [from, to, status] : edd) {
        std::cout << "Дорога " << from << " -> " << to
            << ": статус " << status << "\n";
    }
    return 0;
}