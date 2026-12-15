from pybind11.setup_helpers import Pybind11Extension, build_ext
from setuptools import setup

ext_modules = [
    Pybind11Extension(
        "graph_module",
        sources = ["Graph_wrap.cpp", "Graph.cpp"],
        ),
]

setup(
    name = "graph_module",
    version = "0.1",
    ext_modules = ext_modules,
    cmdclass = { "build_ext": build_ext },
    )
