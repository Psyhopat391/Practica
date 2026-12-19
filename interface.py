import math
import queue
import threading
import time
from collections import Counter
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import tkintermapview
import graph_module
import osm_loader

ROAD_TYPES = {
    0: ("#4CAF50", "Просёлочная"), 
    1: ("#8D6E63", "Местная"),
    2: ("#1E88E5", "Междугородняя"),
    3: ("#8E24AA", "Магистраль"),
    4: ("#212121", "Федеральная трасса"),
}
COLOR_UNKNOWN = "#9E9E9E"   #на всякий случай, если статус вне 0..4
COLOR_FILLED = "#FFB300"    #данные введены, расчёта ещё не было
COLOR_HOVER = "#00BCD4"     #дорога под курсором
WIDTH_NORMAL, WIDTH_FILLED, WIDTH_HOVER = 4, 6, 8

MIN_LOAD_ZOOM = 10          #дороги грузятся, только если масштаб не меньше
MAX_CELLS = 12              #максимум ячеек в кадре
RETRY_AFTER = 30            #сек до повтора неудавшейся ячейки
PICK_PX = 6                 #допуск наведения в пикселях
GRID = 0.02                 #размер ячейки пространственного индекса, градусы
OSM_TILES = "https://a.tile.openstreetmap.org/{z}/{x}/{y}.png"
BG = "#FAFAFA"

def make_button(parent, text, color, command, **kw):
    return tk.Button(parent, text=text, bg=color, fg="white", activebackground=color,
                     activeforeground="white", relief="flat", cursor="hand2",
                     font=("Segoe UI", 12, "bold"), command=command, **kw)

def seg_dist(py, px, ay, ax, by, bx):
    dy, dx = by - ay, bx - ax
    length = dy * dy + dx * dx
    t = 0 if length == 0 else max(0, min(1, ((py - ay) * dy + (px - ax) * dx) / length))
    return math.hypot(py - (ay + t * dy), px - (ax + t * dx))

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Моделирование транспортных потоков")
        self.geometry("1000x700")
        #False = ввод машин/час, True = ввод готового коэффициента
        self.mode_var = tk.BooleanVar(value=False)

        container = tk.Frame(self)
        container.pack(fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        for F in (MainMenu, SettingsScreen, WorkScreen):
            self.frames[F] = F(container, self)
            self.frames[F].grid(row=0, column=0, sticky="nsew")
        self.show(MainMenu)

    def show(self, frame_class):
        frame = self.frames[frame_class]
        frame.tkraise()
        if hasattr(frame, "on_show"):
            frame.on_show()

class MainMenu(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        tk.Label(self, text="КСОДД", font=("Segoe UI", 32, "bold"),
                 bg=BG, fg="#263238").pack(pady=(80, 8))
        tk.Label(self, text="Классификация дорог по загруженности",
                 font=("Segoe UI", 12), bg=BG, fg="#546E7A").pack(pady=(0, 40))
        buttons = tk.Frame(self, bg=BG)
        buttons.pack(expand=True)
        for text, color, cmd in [
            ("Начать работу", "#3ED219", lambda: app.show(WorkScreen)),
            ("Настройки", "#5C6BC0", lambda: app.show(SettingsScreen)),
            ("Выйти", "#EF5350", app.destroy),
        ]:
            make_button(buttons, text, color, cmd, width=22, pady=6).pack(pady=12)

class SettingsScreen(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        tk.Label(self, text="Настройки", font=("Segoe UI", 22, "bold"),
                 bg=BG).pack(pady=(40, 20))
        tk.Label(self, text="Формат ввода загруженности дорог:",
                 font=("Segoe UI", 12), bg=BG).pack(pady=(0, 12))
        row = tk.Frame(self, bg=BG)
        row.pack()
        for text, value in [("Интенсивность n, машин/час", False),
                            ("Готовый коэффициент загруженности z, z из [0, 1]", True)]:
            tk.Radiobutton(row, text=text, font=("Segoe UI", 11), bg=BG,
                           variable=app.mode_var, value=value).pack(side="left", padx=30)
        make_button(self, "Назад", "#78909C", lambda: app.show(MainMenu),
                    padx=20, pady=6).pack(pady=30)

class Legend(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="white", highlightthickness=1,
                         highlightbackground="#B0BEC5", padx=10, pady=8)
        items = [ROAD_TYPES[n] for n in sorted(ROAD_TYPES)]
        items.append((COLOR_FILLED, "Введено, не рассчитано"))
        for i, (color, name) in enumerate(items):
            tk.Frame(self, bg=color, width=26, height=6).grid(row=i, column=0, padx=(0, 8), pady=3)
            tk.Label(self, text=name, font=("Segoe UI", 9), bg="white",
                     fg="#37474F").grid(row=i, column=1, sticky="w")

class WorkScreen(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg="#ECEFF1")
        self.app = app
        self.roads = {}      #id отрезка -> данные из OSM (+ v_from, v_to, region)
        self.grid_idx = {}   #ячейка сетки -> [(id отрезка, номер сегмента), ...]
        self.by_node = {}    #узел OSM -> [id отрезков, у которых он конец]
        self._groups = {}    #id отрезка -> множество отрезков его дороги (кэш)
        self.entries = {}    #id отрезка -> {"value", "mode", "type"}
        self.results = {}    #id отрезка -> тип, вернувшийся из C++
        self.paths = []      #постоянные линии введённых дорог (длинные ломаные, не отрезки)
        self.hover_group = None   #отрезки дороги под курсором
        self.hover_paths = []     #линии подсветки
        self._vids = {}      #OSM-узел -> компактный номер вершины графа
        self._press = None   #координаты нажатия (отличить клик от перетаскивания)
        #ИЗМЕНЕНО: кэш ячеек ключится парой (код области, key) - переживает смену области
        #значение: "queued" | "done" | (время, текст ошибки)
        self.cells = {}
        self._jobs, self._done = queue.Queue(), queue.Queue()
        self._started = False

        self.region_code = None     #код ISO3166-2 выбранного региона, None = не выбран
        self.region_bbox = None     #(юг, запад, север, восток) выбранного региона
        self._regions = {}          #имя -> (код, bbox)

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        top = tk.Frame(self, bg="#ECEFF1")
        top.grid(row=0, column=0, sticky="ew", padx=8, pady=6)
        make_button(top, "← В меню", "#78909C", lambda: app.show(MainMenu),
                    padx=12).pack(side="left")

        #Выбор области, приложение оценивает статусы отдельно по областям.
        try:
            regions = osm_loader.load_regions()
        except Exception:
            regions = []
        self._regions = {name: (code, tuple(bbox)) for code, name, bbox in regions}
        self.region_var = tk.StringVar()
        if regions:
            self.region_cb = ttk.Combobox(top, textvariable=self.region_var,
                                          state="readonly", width=42,
                                          font=("Segoe UI", 10))
            self.region_cb["values"] = [name for _, name, _ in regions]
            self.region_cb.current(next((i for i, (_, name, _) in enumerate(regions)
                                         if name == "Новосибирская область"), 0))
            self.region_cb.pack(side="left", padx=8)
            self.region_cb.bind("<<ComboboxSelected>>",
                                lambda e: self._select_region(e.widget.get()))
            #выбранный по умолчанию регион сразу активируем
            self._select_region(self.region_cb.get(), initial=True)
        else:
            tk.Label(top, text="regions.json не найден — запустите build_regions.py",
                     font=("Segoe UI", 10), fg="#C62828",
                     bg="#ECEFF1").pack(side="left", padx=8)

        self.status_var = tk.StringVar()
        tk.Label(top, textvariable=self.status_var, font=("Segoe UI", 10),
                 bg="#ECEFF1", fg="#546E7A").pack(side="left", padx=14)

        holder = tk.Frame(self, bg="#ECEFF1")
        holder.grid(row=1, column=0, sticky="nsew")
        self.map = tkintermapview.TkinterMapView(holder, corner_radius=0)
        self.map.pack(fill="both", expand=True)
        self.map.set_tile_server(OSM_TILES, max_zoom=19)
        self.map.min_zoom = 6
        self.map.set_position(55.2, 79.8)   #старт: Новосибирск
        self.map.set_zoom(7)

        cv = self.map.canvas
        cv.bind("<Motion>", self._on_motion, add="+")
        cv.bind("<Leave>", lambda e: self._set_hover(None), add="+")
        cv.bind("<ButtonPress-1>", lambda e: setattr(self, "_press", (e.x, e.y)), add="+")
        cv.bind("<ButtonRelease-1>", self._on_release, add="+")

        Legend(holder).place(relx=1.0, x=-12, y=12, anchor="ne")
        calc = tk.Button(holder, text="Рассчитать", font=("Segoe UI", 12, "bold"),
                         bg="#90CAF9", fg="#0D47A1", relief="flat", cursor="hand2",
                         padx=22, pady=8, command=self.calculate)
        calc.bind("<Enter>", lambda e: calc.config(bg="#1976D2", fg="white"))
        calc.bind("<Leave>", lambda e: calc.config(bg="#90CAF9", fg="#0D47A1"))
        calc.place(relx=1.0, rely=1.0, x=-14, y=-14, anchor="se")

    #работа с регионами

    def _select_region(self, name, initial=False):
        #Смена области: стираем ввод, статусы и линии, но оставляем загруженные
        #дороги и кэш ячеек - они общие для всех областей и переиспользуются.
        #initial=True - первый выбор при старте, без перелёта (вид и так стоит)
        code_bbox = self._regions.get(name)
        if code_bbox is None:
            return
        self.region_code, self.region_bbox = code_bbox

        if initial:
            #первый выбор до создания карты - ничего не стираем и не перелетаем
            return

        #стираем только то, что относится к расчёту прошлой области.
        #self.roads, self.grid_idx, self.by_node, self._vids, self._groups
        #и self.cells НЕ трогаем - дороги OSM уникальны глобально, областям
        #они друг другу мешать не могут, а повторная загрузка ячеек с диска
        #и повторная индексация занимают заметное время
        self.map.delete_all_path()          #линии прошлой области и подсветка
        self.entries.clear(); self.results.clear()
        self.paths.clear()
        self.hover_paths.clear(); self.hover_group = None
        self._press = None

        s, w, n, e = self.region_bbox
        self.map.set_position((s + n) / 2, (w + e) / 2)
        self.map.set_zoom(7)
        self.status_var.set(f"Область: {name} — приблизьте карту для загрузки дорог")

    def on_show(self):
        if not self._started:
            self._started = True
            threading.Thread(target=self._worker, daemon=True).start()
            self._tick()

    def _worker(self):
        while True:
            code, key = self._jobs.get()
            try:
                self._done.put((code, key, osm_loader.load_cell(code, key), None))
            except Exception as e:
                self._done.put((code, key, None, str(e)))

    def _tick(self):
        try:
            self._clamp_view()
            while not self._done.empty():
                code, key, roads, error = self._done.get()
                #результаты принимаем для ЛЮБОЙ области - ячейка,
                #докачавшаяся после смены области, не теряется, а дороги
                #пригодятся при возврате в эту область
                ckey = (code, key)
                if error is None:
                    self.cells[ckey] = "done"
                    self._add_roads(code, roads)
                else:
                    self.cells[ckey] = (time.time(), error)

            #ячейки считаются от bbox выбранной области и грузятся
            #только если область выбрана
            cells = (self._visible_cells()
                     if self.region_code and self.map.zoom >= MIN_LOAD_ZOOM else None)
            if cells is not None and len(cells) <= MAX_CELLS:
                now = time.time()
                for key in cells:
                    ckey = (self.region_code, key)   #ключ с кодом области
                    st = self.cells.get(ckey)
                    if st is None or (isinstance(st, tuple) and now - st[0] > RETRY_AFTER):
                        self.cells[ckey] = "queued"
                        self._jobs.put((self.region_code, key))
            self._update_status(cells)
        finally:
            self.after(300, self._tick)

    def _clamp_view(self):
        #зажим камеры по bbox выбранной области
        if not self.region_bbox:
            return
        s, w, n, e = self.region_bbox
        lat, lon = self.map.get_position()
        new = (min(max(lat, s), n), min(max(lon, w), e))
        if new != (lat, lon):
            self.map.set_position(*new)

    def _visible_cells(self):
        w, h = self.map.winfo_width(), self.map.winfo_height()
        if w < 50 or h < 50:
            return []
        north, west = self.map.convert_canvas_coords_to_decimal_coords(0, 0)
        south, east = self.map.convert_canvas_coords_to_decimal_coords(w, h)
        #передаём код области - ячейки только внутри её границ
        return osm_loader.cells_in_bbox(self.region_code, south, west, north, east)

    def _update_status(self, cells):
        if not self.region_code:
            text = "Выберите область"
        elif cells is None:
            text = f"Приблизьте карту (масштаб {MIN_LOAD_ZOOM}+), чтобы загрузились дороги"
        elif len(cells) > MAX_CELLS:
            text = "Слишком большой участок — приблизьте карту"
        else:
            #кэш ячеек ключится парой (код области, key)
            queued = sum(self.cells.get((self.region_code, k)) == "queued" for k in cells)
            failed = [self.cells[(self.region_code, k)] for k in cells
                      if isinstance(self.cells.get((self.region_code, k)), tuple)]
            if queued:
                text = f"Загрузка дорог… осталось участков: {queued}"
            elif failed:
                text = f"Часть участков не загрузилась (повтор через {RETRY_AFTER} с): {failed[0][1][:90]}"
            else:
                text = "Наведите курсор на дорогу и нажмите на неё"
        todo = len({id(self._group(r)) for r in self.entries if r not in self.results})
        if todo:
            text += f" | Введено, не рассчитано дорог: {todo}"
        self.status_var.set(text)

    def _vid(self, key):
        #Номера узлов OSM не влезают в int32 из C++ - нумеруем заново с 0
        return self._vids.setdefault(key, len(self._vids))

    def _add_roads(self, code, roads):
        added = False
        for road in roads:
            rid = road["id"]
            if rid in self.roads:   #отрезок на границе ячеек приходит дважды
                continue
            added = True
            road["region"] = code   #область, из которой дорога загружена
            #кэш
            road.setdefault("ref", "")
            road.setdefault("name", "")
            road.setdefault("highway", "")
            road.setdefault("road_type", 1)
            road.setdefault("from_node", None)
            road.setdefault("to_node", None)
            road["refs"] = {t.strip() for t in road["ref"].split(";") if t.strip()}

            a, b = road["from_node"], road["to_node"]
            road["v_from"] = self._vid(("n", a) if a is not None else ("s", rid))
            #петли в C++ запрещены: кольцо или нет данных - отдельная вершина
            road["v_to"] = self._vid(("n", b) if b is not None and b != a else ("e", rid))
            self.roads[rid] = road

            for node in {a, b} - {None}:
                self.by_node.setdefault(node, []).append(rid)
            self._index(rid, road["coords"])
        if added:
            self._groups.clear()

    def _index(self, rid, coords):
        for i in range(len(coords) - 1):
            (la, lo), (lb, ob) = coords[i], coords[i + 1]
            for cy in range(math.floor(min(la, lb) / GRID), math.floor(max(la, lb) / GRID) + 1):
                for cx in range(math.floor(min(lo, ob) / GRID), math.floor(max(lo, ob) / GRID) + 1):
                    self.grid_idx.setdefault((cy, cx), []).append((rid, i))

    def _linked(self, a, b, plain_ok):
        if a["refs"] & b["refs"]:
            return True
        if a["name"] and a["name"] == b["name"]:
            return True
        #безымянные: склеиваем только там, где дорога просто продолжается (в узле два отрезка)
        return (plain_ok and not (a["refs"] or a["name"] or b["refs"] or b["name"])
                and a["highway"] == b["highway"])

    def _group(self, rid):
        if rid in self._groups:
            return self._groups[rid]
        group, todo = {rid}, [rid]
        while todo:
            cur = self.roads[todo.pop()]
            for node in (cur["from_node"], cur["to_node"]):
                if node is None:
                    continue
                neighbors = self.by_node[node]
                for n in neighbors:
                    if n in group:
                        continue
                    #соседняя область - не склеиваем, статусы считаются
                    #отдельно по областям
                    if self.roads[n].get("region") != cur.get("region"):
                        continue
                    if self._linked(cur, self.roads[n], len(neighbors) == 2):
                        group.add(n)
                        todo.append(n)
        for m in group:
            self._groups[m] = group
        return group

    def _polylines(self, members):
        at_node = {}
        for m in members:
            for node in (self.roads[m]["from_node"], self.roads[m]["to_node"]):
                if node is not None:
                    at_node.setdefault(node, []).append(m)
        free, lines = set(members), []

        def grow(coords, tail, front):
            while True:
                nxt = next((n for n in at_node.get(tail, ()) if n in free), None)
                if nxt is None:
                    return coords
                free.discard(nxt)
                r = self.roads[nxt]
                pts = r["coords"] if r["from_node"] == tail else r["coords"][::-1]
                tail = r["to_node"] if r["from_node"] == tail else r["from_node"]
                coords = pts[::-1][:-1] + coords if front else coords + pts[1:]

        while free:
            r = self.roads[free.pop()]
            coords = grow(list(r["coords"]), r["to_node"], False)
            lines.append(grow(coords, r["from_node"], True))
        return lines

    def _draw(self, members, color, width):
        return [self.map.set_path(line, color=color, width=width)
                for line in self._polylines(members)]

    def _set_hover(self, rid):
        if rid is not None and self.hover_group is not None and rid in self.hover_group:
            return   #та же дорога - ничего не перерисовываем
        for p in self.hover_paths:
            p.delete()
        self.hover_paths, self.hover_group = [], None
        if rid is not None:
            self.hover_group = self._group(rid)
            self.hover_paths = self._draw(self.hover_group, COLOR_HOVER, WIDTH_HOVER)
        self.map.canvas.config(cursor="hand2" if rid is not None else "")

    def _repaint(self):
        for p in self.paths:
            p.delete()
        buckets = {}   #(цвет, толщина) -> отрезки
        for rid in self.entries:
            #цвет по статусу дороги (0..4, по z), вернувшемуся из C++
            style = ((ROAD_TYPES.get(self.results[rid], (COLOR_UNKNOWN,))[0], WIDTH_NORMAL)
                     if rid in self.results
                     else (COLOR_FILLED, WIDTH_FILLED))
            buckets.setdefault(style, []).append(rid)
        self.paths = [p for (color, width), members in buckets.items()
                      for p in self._draw(members, color, width)]

    def _pick(self, x, y):
        if self.map.zoom < MIN_LOAD_ZOOM:
            return None
        lat, lon = self.map.convert_canvas_coords_to_decimal_coords(x, y)
        tol = abs(self.map.convert_canvas_coords_to_decimal_coords(x, y + PICK_PX)[0] - lat)
        k = math.cos(math.radians(lat))   #градус долготы короче градуса широты
        best, best_d = None, tol
        for cy in range(math.floor((lat - tol) / GRID), math.floor((lat + tol) / GRID) + 1):
            for cx in range(math.floor((lon - tol / k) / GRID), math.floor((lon + tol / k) / GRID) + 1):
                for rid, i in self.grid_idx.get((cy, cx), ()):
                    pts = self.roads[rid]["coords"]
                    d = seg_dist(lat, lon * k, pts[i][0], pts[i][1] * k,
                                 pts[i + 1][0], pts[i + 1][1] * k)
                    if d < best_d:
                        best, best_d = rid, d
        return best

    def _on_motion(self, event):
        if not event.state & 0x0100:     #не тащим карту
            self._set_hover(self._pick(event.x, event.y))

    def _on_release(self, event):
        press, self._press = self._press, None
        if press is None or abs(event.x - press[0]) > 4 or abs(event.y - press[1]) > 4:
            return
        rid = self._pick(event.x, event.y)
        if rid is not None:
            self.on_road_click(rid)

    def on_road_click(self, rid):
        members = self._group(rid)
        mode = self.app.mode_var.get()
        old = self.entries.get(rid)
        title = next((" ".join(filter(None, (self.roads[m]["ref"], self.roads[m]["name"])))
                      for m in members if self.roads[m]["ref"] or self.roads[m]["name"]),
                     "Дорога без названия")
        prompt = ("Коэффициент загруженности z (≥ 0):" if mode
                  else "Интенсивность, авто/час (≥ 0):")
        value = simpledialog.askfloat(
            title, prompt, parent=self.winfo_toplevel(), minvalue=0, maxvalue=1e9,
            initialvalue=old["value"] if old and old["mode"] == mode else None)
        self._press = None
        if value is None:
            return

        rtype = Counter(self.roads[m]["road_type"] for m in members).most_common(1)[0][0]
        for m in members:               #число относится ко всей дороге
            self.entries[m] = {"value": value, "mode": mode, "type": rtype}
            self.results.pop(m, None)   #прошлый результат устарел
        self._set_hover(None)           #подсветка вернётся при следующем движении мыши
        self._repaint()

    def calculate(self):
        if not self.entries:
            messagebox.showinfo("Расчёт", "Нет данных: нажмите на дорогу и введите значение.")
            return

        #Отрезки, догрузившиеся в уже заполненную дорогу, наследуют её данные
        seen = set()
        for rid in list(self.entries):
            group = self._group(rid)
            if id(group) not in seen:
                seen.add(id(group))
                for m in group:
                    self.entries.setdefault(m, self.entries[rid])

        #Граф собираем заново: повторный ввод не задваивает рёбра.
        #граф содержит только дороги текущей области
        graph = graph_module.Graph()
        edges = {}   #(from, to) -> [id отрезков в порядке добавления]
        try:
            for v in sorted({v for rid in self.entries
                             for v in (self.roads[rid]["v_from"], self.roads[rid]["v_to"])}):
                graph.add_vertex(v)
            for rid, e in self.entries.items():
                r = self.roads[rid]
                graph.set_use_intensity_mode(e["mode"])
                graph.add_edge(r["v_from"], r["v_to"], e["value"], e["type"])
                edges.setdefault((r["v_from"], r["v_to"]), []).append(rid)
            records = graph.assign_statuses()   #[(from, to, статус), ...]
        except Exception as exc:
            messagebox.showerror("Ошибка расчёта", str(exc))
            return

        new_results = {edges[(f, t)].pop(0): status for f, t, status, *_ in records}
        self.results.update(new_results)
        self._set_hover(None)
        self._repaint()

if __name__ == "__main__":
    App().mainloop()