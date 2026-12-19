#include "Graph.h"

namespace {
	//Сравниваем пару целиком: сначала номер соседа, потом вес. 
	//Так параллельные рёбра лежат в предсказуемом порядке
	bool first_less(const Edge& a, const Edge& b) {
		if (a.to != b.to) return a.to < b.to;
		return a.weight < b.weight;
	}
	bool num_less(const Vertex& d1, const Vertex& d2) {
		return d1.Num() < d2.Num();
	}

	//Эталонная пропускная способность по типу дороги (авто/ч).
	//default (вне 0..4) = 1.0 — вес считается готовым коэффициентом
	double capacityByType(int roadType) {
		switch (roadType) {
		case 0: return 50.0; //просёлочная дорога
		case 1: return 100.0; //местная дорога
		case 2: return 500.0; //междугородняя
		case 3: return 1000.0; //трасса (магистраль)
		case 4: return 1800.0; //трасса федерального значения
		default: return 1.0;
		}
	}

	int classifyStatus(double z) {
		if (z < 0.30) return 0;
		if (z < 0.50) return 1;
		if (z < 0.70) return 2;
		if (z < 0.90) return 3;
		return 4;
	}
}


void Vertex::group() {
	std::sort(connect.begin(), connect.end(), first_less);
}

Graph::Graph(int vertex, const std::vector<Vertex>& verts) {
	if (vertex < 0) throw std::invalid_argument("Количество вершин не может быть отрицательным");

	//Вершины с одинаковыми номерами недопустимы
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


int Graph::findVertexIndex(int num) const {
	for (int i = 0; i < v.size(); i++)
		if (v[i].Num() == num) return static_cast<int>(i);
	return -1;
}

void Graph::addEdge(int from, int to, double weight, int roadType) {
	if (weight < 0)
		throw std::invalid_argument("Вес не может быть отрицательным");
	if (from == to)
		throw std::invalid_argument("Петли запрещены");

	int idx = findVertexIndex(from);
	if (idx < 0)
		throw std::invalid_argument("Вершины-источника нет в графе");

	double capacity = capacityByType(roadType);
	//Нормировка по флагу Mode
	double z = Mode ? weight : weight / capacity;

	v[idx].addEdge(Edge{ to, z, capacity });
	edg++;
}
void Graph::addVertex(int num) {
	if (num < 0)
		throw std::invalid_argument("Номер вершины не может быть отрицательным");
	if (findVertexIndex(num) >= 0)
		throw std::invalid_argument("Вершина с таким номером уже существует");
	v.emplace_back(num);
	vertex++;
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
			std::cout << edges[i].to << "(" << std::fixed << std::setprecision(2)
				<< edges[i].weight << ")";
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

std::vector<std::tuple<int, int, int>> Graph::assignStatuses() const {
	std::vector<std::tuple<int, int, int>> result;
	result.reserve(edg);

	for (const auto& vert : v) { //обходим все вершины
		for (const auto& e : vert.Connect()) { //обходим все исходящие рёбра
			//вес ребра e.weight - готовый коэффициент z:
			//нормировка (weight / capacity) была выполнена в addEdge
			result.emplace_back(vert.Num(), e.to, classifyStatus(e.weight));
		}
	}
	return result;
}