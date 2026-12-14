#pragma once
#ifndef GRAPH_H
#define GRAPH_H
#include <vector>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <tuple>
#include <cmath>
#include <algorithm>

struct Edge {
	int to;
	double weight;   // итоговый коэффициент загруженности z [0; +inf)
	double capacity; // эталонна€ пропускна€ способность (авто/ч) Ч дл€ справки и пересчЄта, нужна только в режиме интенсивности
};

class Vertex { //вершина хранит рЄбра
private:
	std::vector<Edge> connect;
	int num;
public:
	Vertex(int num) : num(num) {}
	Vertex(int num, const std::vector<Edge>& connect) : num(num), connect(connect) {}
	~Vertex() = default;

	void addEdge(const Edge& e) { connect.push_back(e); }
	int Num() const { return num; }
	const std::vector<Edge>& Connect() const { return connect; }

	bool test_num() const { return Num() >= 0; };
	bool isolated() const { return connect.empty(); }
	void group(); //сортировка рЄбер
};

class Graph { //класс ориентированных графов (мультирЄбра разрешены)
private:
	// –ежим нормировки весов:
	// true  - вес приходит сразу готовой загруженностью z [0; +inf)
	// false - вес приходит как машин/в час, нормируем: z = weight / capacity
	bool Mode = true;
	int vertex;
	int edg;
	std::vector<Vertex> v;

	int findVertexIndex(int num) const; //индекс вершины по еЄ номеру, -1 если нет

public:
	Graph() : vertex(0), edg(0) {}
	Graph(int vertex, const std::vector<Vertex>& verts);
	~Graph() = default;

	void addVertex(int num);
	void addEdge(int from, int to, double weight, int roadType);

	bool getUseIntensityMode() const { return Mode; }
	void setUseIntensityMode(bool mode) { Mode = mode; }

	int Vert() const { return vertex; }
	int Edg() const { return edg; }
	const std::vector<Vertex>& V() const { return v; }

	std::vector<std::tuple<int, int, int>> assignStatuses() const; //(from, to, статус 0..4)

	bool test_edg() const;
	bool test_vertex() const;
	bool empty() const;
	void sorted();
	void print() const;
};
#endif