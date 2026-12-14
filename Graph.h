#pragma once
#ifndef GRAPH_H
#define GRAPH_H
#include <vector>
#include <iomanip>
#include <iostream>

class Vertex {
private:
	std::vector<std::pair<int, double>> connect; //реализация рёбер
	int num; //номер вершины
public:
	Vertex(int num) : num(num), connect({}) {}; //конструктор по умолчанию
	Vertex(int num, std::vector<std::pair<int, double>>& connect); //конструктор
	~Vertex() = default; //деструктор
	void addEdge(int to, double weight);
	int Num() const { return this->num; };
	std::vector<std::pair<int, double>> Connect() const { return connect; }
	bool test_num() const;
	bool isValid() const;
	bool isolated() const;
	void group(); //сортировка по номерам вершин
};

class Graph { //класс полных ориентированных графов
private:
	int vertex; //кол-во вершин
	int edg; //кол-во рёбер
	std::vector<Vertex> v; //реализация вершин
public:
	Graph() : vertex(0), edg(0) {};
	Graph(int vertex, const std::vector<Vertex>& verts); //конструктор
	~Graph() = default; //деструктор
	void addVertex(const Vertex& v);
	int Vert() const { return this->vertex; };
	int Edg() const { return this->edg; };
	std::vector<Vertex> V() const { return this->v; }
	bool test_edg() const;
	bool test_vertex() const;
	bool empty() const;
	void sorted(); //сортировка по номерам вершин
	void print() const;
};
#endif