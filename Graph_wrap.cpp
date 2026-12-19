#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "Graph.h"

namespace py = pybind11;

PYBIND11_MODULE(graph_module, m) {
	m.doc() = "Обёртка класса Graph: граф дорог с нормировкой загруженности";

	py::class_<Edge>(m, "Edge")
		.def_readonly("to", &Edge::to)
		.def_readonly("weight", &Edge::weight)
		.def_readonly("capacity", &Edge::capacity);

	py::class_<Vertex>(m, "Vertex")
		.def(py::init<int>())
		.def("num", &Vertex::Num)
		.def("isolated", &Vertex::isolated)
		.def("connect", &Vertex::Connect); //список объектов Edge

	py::class_<Graph>(m, "Graph")
		.def(py::init<>())
		//Режим нормировки: true - готовый коэффициент, false - машин/час
		.def("set_use_intensity_mode", &Graph::setUseIntensityMode)
		.def("get_use_intensity_mode", &Graph::getUseIntensityMode)
		.def("add_vertex", &Graph::addVertex)
		//roadType: 0-просёлочная, 1-местная, 2-междугородняя, 3-трасса, 4-федеральная,
		//прочее - вес считается готовым коэффициентом (capacity = 1)
		.def("add_edge", &Graph::addEdge)
		.def("vert", &Graph::Vert)
		.def("edg", &Graph::Edg)
		.def("sorted", &Graph::sorted)
		.def("empty", &Graph::empty)
		.def("assign_statuses", &Graph::assignStatuses) //[(from, to, статус 0..4), ...]
		.def("print", &Graph::print);
}