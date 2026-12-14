#include "Graph.h"
#include <algorithm>

namespace {
	//Сравниваем пару целиком: сначала номер соседа, потом вес. 
	//Так параллельные рёбра лежат в предсказуемом порядке
	bool first_less(const std::pair<int, double>& d1, const std::pair<int, double>& d2) {
		return d1 < d2;
	}
	bool num_less(const Vertex& d1, const Vertex& d2) {
		return d1.Num() < d2.Num();
	}
}

void Vertex::group() {
	std::sort(connect.begin(), connect.end(), first_less);
}
void Vertex::addEdge(int to, double weight) {
	if (to < 0) throw std::invalid_argument("Номер вершины-соседа не может быть отрицательным");
	if (to == num) throw std::invalid_argument("Петли запрещены");
	if (weight < 0) throw std::invalid_argument("Загруженность(вес) не может быть отрицательной");
	//Проверку "ребро уже существует" исключаем - возможно существование скольки угодно дорог между н.п
	connect.emplace_back(to, weight);
}

bool Vertex::test_num() const {
	return Num() >= 0;
}
bool Vertex::isolated() const {
	return connect.empty();
}
bool Vertex::isValid() const {
	return num >= 0;
}

Graph::Graph(int vertex, const std::vector<Vertex>& verts) {
	if (vertex < 0) throw std::invalid_argument("Количество вершин не может быть отрицательным");

	// Вершины с одинаковыми номерами недопустимы
	std::vector<int> nums;
	nums.reserve(verts.size());
	for (const auto& vert : verts) nums.push_back(vert.Num());
	std::sort(nums.begin(), nums.end());
	if (std::adjacent_find(nums.begin(), nums.end()) != nums.end()) 
		throw std::invalid_argument("Вершины с одинаковыми номерами недопустимы");

	this->vertex = vertex;
	v = verts;

	edg = 0;
	for (const auto& vert : this->v) edg += static_cast<int>(vert.Connect().size());
}

void Graph::addVertex(const Vertex& vert) {
	v.push_back(vert);
	vertex = static_cast<int>(v.size());
	edg += static_cast<int>(vert.Connect().size());
}
void Graph::sorted() {
	std::sort(v.begin(), v.end(), num_less);
}
void Graph::print() const {
	std::cout << "\n===== Граф =====\n";
	std::cout << "Вершин: " << Vert() << ", Рёбер: " << Edg() << "\n\n";

	for (const auto& v : V()) {
		std::cout << "Вершина " << v.Num();
		if (v.isolated()) {
			std::cout << " (изолированная)\n";
			continue;
		}
		std::cout << " -> ";
		const auto& edges = v.Connect();
		for (int i = 0; i < edges.size(); i++) {
			std::cout << edges[i].first << "(" << std::fixed << std::setprecision(2)
				<< edges[i].second << ")";
			if (i + 1 < edges.size()) std::cout << ", ";
		}
		std::cout << "\n";
	}
	std::cout << "================\n";
}

bool Graph::test_edg() const {
	return Edg() >= 0;
}
bool Graph::test_vertex() const {
	return Vert() == static_cast<int>(V().size());
}
bool Graph::empty() const {
	return Vert() == 0 || v.empty();
}