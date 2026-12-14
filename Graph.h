#pragma once
#ifndef GRAPH_H
#define GRAPH_H
#include <vector>
#include <iomanip>
#include <iostream>
#include <stdexcept>

class Vertex {
private:
	std::vector<std::pair<int, double>> connect; //реализация рёбер
	int num; //номер вершины
public:
	Vertex(int num) : num(num), connect({}) {}; //конструктор по умолчанию
	Vertex(int num, std::vector<std::pair<int, double>>& connect) : num(num), connect(connect) {}; //конструктор
	~Vertex() = default; //деструктор
	void addEdge(int to, double weight);
	int Num() const { return num; };
	const std::vector<std::pair<int, double>>& Connect() const { return connect; }
	bool test_num() const;
	bool isValid() const;
	bool isolated() const;
	void group(); //сортировка рёбер
};

class Graph { //класс ориентированных графов (мультирёбра разрешены)
private:
	int vertex; //кол-во вершин
	int edg; //кол-во рёбер
	std::vector<Vertex> v; //реализация вершин
public:
	Graph() : vertex(0), edg(0) {}; //конструктор по умолчанию
	Graph(int vertex, const std::vector<Vertex>& verts); //конструктор
	~Graph() = default; //деструктор
	void addVertex(const Vertex& vert);
	int Vert() const { return vertex; };
	int Edg() const { return edg; };
	const std::vector<Vertex>& V() const { return v; }
	bool test_edg() const;
	bool test_vertex() const;
	bool empty() const;
	void sorted(); //сортировка вершин
	void print() const;
};
#endif