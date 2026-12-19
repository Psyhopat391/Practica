import json
import math
import os
import re
import requests
import sys

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

#классы дорог, которые тянем
HIGHWAY_CLASSES = [
    "motorway", "trunk", "primary", "secondary",
    "tertiary", "unclassified", "residential", "track",
]

#0 - просёлочная, 1 - местная, 2 - междугородняя, 3 - магистраль, 4 - федеральная
ROAD_TYPE_BY_HIGHWAY = {
    "motorway": 4,        #автомагистраль
    "trunk": 4,           #федеральная трасса
    "primary": 3,         #магистральная улично-дорожная сеть
    "secondary": 3,       #магистраль
    "tertiary": 2,        #междугородняя / прочие значимые дороги
    "unclassified": 1,    #местная (сельские проезды, дороги без категории)
    "residential": 1,     #местная (городские улицы)
    "living_street": 1,   #местная (пешеходный приоритет)

    "track": 0,           #просёлочная (грунтовка, лесная/полевая дорога)
}

#Размер ячейки в градусах (широта x долгота)
CELL_LAT = 0.5
CELL_LON = 1.0

BASE_DIR = (os.path.dirname(sys.executable) if getattr(sys, "frozen", False)
            else os.path.dirname(os.path.abspath(__file__)))
CACHE_DIR = os.path.join(BASE_DIR, "roads_cells")          #roads_cells/<код области>/

#сначала ищет рядом regions.json, иначе в замороженном виде лежит в _internal (sys._MEIPASS) - туда его
#кладёт PyInstaller из datas .spec; рядом с .exe его нет
REGIONS_FILE = (os.path.join(sys._MEIPASS, "regions.json")
                if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS")
                else os.path.join(BASE_DIR, "regions.json"))

_regions_cache = None   #ленивый кэш: код -> (юг, запад, север, восток)

def load_regions():
    """[(код, название, (юг, запад, север, восток)), ...] из regions.json."""
    with open(REGIONS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [(r["code"], r["name"], tuple(r["bbox"])) for r in data]

def _region_bboxes():
    """Ленивый разбор regions.json в словарь код -> bbox."""
    global _regions_cache
    if _regions_cache is None:
        _regions_cache = {code: bbox for code, _name, bbox in load_regions()}
    return _regions_cache

def cells_in_bbox(code, south, west, north, east):
    """Ячейки (i, j), пересекающие прямоугольник внутри области code.
    Origin нумерации - юго-западный угол bbox самой области."""
    s0, w0, n0, e0 = _region_bboxes()[code]
    south, north = max(south, s0), min(north, n0)
    west, east = max(west, w0), min(east, e0)
    if south >= north or west >= east:
        return []
    i1, i2 = int(math.floor((south - s0) / CELL_LAT)), int(math.floor((north - s0) / CELL_LAT))
    j1, j2 = int(math.floor((west - w0) / CELL_LON)), int(math.floor((east - w0) / CELL_LON))
    return [(i, j) for i in range(i1, i2 + 1) for j in range(j1, j2 + 1)]

def _cell_bbox(code, key):
    """Прямоугольник ячейки key внутри области code."""
    i, j = key
    s0, w0, _, _ = _region_bboxes()[code]
    return (round(s0 + i * CELL_LAT, 4), round(w0 + j * CELL_LON, 4),
            round(s0 + (i + 1) * CELL_LAT, 4), round(w0 + (j + 1) * CELL_LON, 4))

def _build_query(bbox, code):
    """Запрос Overpass: дороги класса 1..4 внутри bbox и внутри области code."""
    classes = "|".join(HIGHWAY_CLASSES)
    s, w, n, e = bbox
    return (
        "[out:json][timeout:60];\n"
        f'area["ISO3166-2"="{code}"]["admin_level"="4"]->.a;\n'
        f'way(area.a)({s},{w},{n},{e})["highway"~"^({classes})$"];\n'
        "out geom;"
    )

def _parse(data):
    roads = []
    for el in data.get("elements", []):
        geom = el.get("geometry")
        if el.get("type") != "way" or not geom or len(geom) < 2:
            continue
        tags = el.get("tags", {})
        hw = tags.get("highway", "")
        nodes = el.get("nodes") or []
        roads.append({
            "id": el["id"],
            "highway": hw,
            "name": tags.get("name", ""),
            "ref": tags.get("ref", ""),   #номер дороги
            "road_type": ROAD_TYPE_BY_HIGHWAY.get(hw, 1),   #нет тега - считаем местной
            "from_node": nodes[0] if nodes else None,
            "to_node": nodes[-1] if nodes else None,
            "coords": [(p["lat"], p["lon"]) for p in geom],  #[(lat, lon), ...]
        })
    return roads

def _short(text):
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()[:120]

def _fetch(url, bbox, code):
    resp = requests.post(
        url, data={"data": _build_query(bbox, code)},
        headers={"User-Agent": "KSODD-student-project/0.1"},
        timeout=(10, 90),
    )
    resp.raise_for_status()
    text = resp.text.lstrip()
    if not text.startswith("{"):
        raise RuntimeError(f"ответ не JSON: {_short(text)}")
    data = resp.json()
    remark = data.get("remark", "")
    if remark and "error" in remark.lower():
        raise RuntimeError(f"remark: {remark[:120]}")
    return _parse(data)

def load_cell(code, key):
    """Дороги одной ячейки ОБЛАСТИ code: из кэша или из Overpass.
    Бросает исключение при неудаче."""
    path = os.path.join(CACHE_DIR, code, f"{key[0]}_{key[1]}.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            pass  #битый файл - качаем заново

    bbox = _cell_bbox(code, key)
    errors = []
    for url in OVERPASS_URLS:
        try:
            roads = _fetch(url, bbox, code)
        except (requests.RequestException, ValueError, RuntimeError) as e:
            errors.append(f"{url.split('/')[2]}: {e}")
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(roads, f, ensure_ascii=False)
        return roads
    raise RuntimeError("; ".join(errors))