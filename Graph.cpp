#include "Graph.h"
#include <algorithm>

Vertex::Vertex(int num, std::vector<std::pair<int, double>>& connect) {
	this->num = num;
	for (int i = 0; i < connect.size(); i++) {
		this->connect.push_back(connect[i]);
	}
}
bool Vertex::test_num() const {
	if (Num() < 0) {
		return false;
	}
	return true;
}
bool Vertex::isolated() const {
	if (Connect().empty()) {
		return true;
	}
	return false;
}
bool first_less(const std::pair<int, double>& d1, const std::pair<int, double>& d2) {
	return d1.first < d2.first;
}
void Vertex::group() {
	std::sort(this->connect.begin(), this->connect.end(), first_less);
}
bool Vertex::isValid() const {
	return this->num >= 0;
}
void Vertex::addEdge(int to, double weight) {
	if (to < 0)
		throw std::invalid_argument("Номер вершины-соседа не может быть отрицательным");
	if (to == num)
		throw std::invalid_argument("Петли запрещены");

	this->connect.emplace_back(to, weight);
}

Graph::Graph(int vertex, const std::vector<Vertex>& verts) {
	if (vertex < 0)
		throw std::invalid_argument("Количество вершин не может быть отрицательным");

	this->vertex = vertex;
	this->v = verts;

	this->edg = 0;
	for (const auto& vert : this->v)
		this->edg += static_cast<int>(vert.Connect().size());
}
void Graph::addVertex(const Vertex& v) {
	this->v.push_back(v);
	this->vertex = static_cast<int>(V().size());
	this->edg += static_cast<int>(v.Connect().size());
}
bool Graph::test_edg() const {
	if (Vert() != V().size())
		return false;
	if (Edg() < 0 || Edg() > Vert() * (Vert() - 1)) {
		return false;
	}
	return true;
}
bool Graph::test_vertex() const {
	if (Vert() != V().size()) {
		return false;
	}
	return true;
}
bool Graph::empty() const {
	if (Vert() == 0 || V().empty()) {
		return true;
	}
	return false;
}
bool num_less(const Vertex& d1, const Vertex& d2) {
	return d1.Num() < d2.Num();
}
void Graph::sorted() {
	std::sort(this->v.begin(), this->v.end(), num_less);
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
		for (size_t i = 0; i < edges.size(); ++i) {
			std::cout << edges[i].first << "(" << std::fixed << std::setprecision(2)
				<< edges[i].second << ")";
			if (i + 1 < edges.size()) std::cout << ", ";
		}
		std::cout << "\n";
	}
	std::cout << "================\n";
}