import graph_module

g = graph_module.Graph()
g.add_vertex(0); g.add_vertex(1)
g.set_use_intensity_mode(False)      # вводим машины/час
g.add_edge(0, 1, 600, 3)             # 600 авто/ч по трассе (cap=1000) -> z=0.6
print(g.assign_statuses())           # [(0, 1, 2)] — статус 2, междугородняя