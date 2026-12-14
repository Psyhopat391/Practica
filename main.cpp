#include <string>
#include <limits>
#include <stdexcept>
#include "Graph.h"

void clearInput() {
    std::cin.clear();
    std::cin.ignore(std::numeric_limits<std::streamsize>::max(), '\n');
}

#include <windows.h>
int main() {
    SetConsoleCP(1251);
    SetConsoleOutputCP(1251);
    setlocale(LC_ALL, "Russian");

    Graph gr;
    std::vector<Vertex> tempVert;

    std::cout << "=== Создание ориентированного графа ===\n";
    std::cout << "Ввод вершин и исходящих рёбер.\n";
    std::cout << "Для завершения ввода вершин введите -1\n\n";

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
            Vertex v(num);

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

                try {
                    v.addEdge(to, weight);
                }
                catch (const std::exception& e) {
                    std::cerr << "  Ошибка: " << e.what() << "\n";
                }
            }

            tempVert.push_back(v);
            std::cout << "Вершина " << num << " добавлена\n\n";
        }
        catch (const std::exception& e) {
            std::cerr << "Ошибка: " << e.what() << "\n\n";
        }
    }

    // Формируем граф
    try {
        gr = Graph(static_cast<int>(tempVert.size()), tempVert);
        gr.sorted();

        if (!gr.test_edg()) {
            throw std::runtime_error("Граф получился некорректным");
        }

        gr.print();
    }
    catch (const std::exception& e) {
        std::cerr << "Не удалось создать граф: " << e.what() << "\n";
        return 1;
    }

    return 0;
}