import json
import math
import os
import re
import requests

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

# какие классы дорог тянем
HIGHWAY_CLASSES = ["motorway", "trunk", "primary", "secondary"]

# 1 - просёлочная, 2 - местная, 3 - трасса, 4 - федеральная
ROAD_TYPE_BY_HIGHWAY = {
    "motorway": 4,
    "trunk": 4,
    "primary": 3,
    "secondary": 2,
    "tertiary": 2,
    "unclassified": 1,
    "track": 1,
}

# приблизительный охват области в порядке юг, запад, север, восток
OBLAST_BBOX = (52.8, 74.5, 57.8, 85.5)
OBLAST_CENTER = (55.2, 79.8)

# Размер ячейки в градусах (широта x долгота)
CELL_LAT = 0.5
CELL_LON = 1.0

CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "roads_cells")


def cells_in_bbox(south, west, north, east):
    # список ячеек (i, j), пересекающих прямоугольник
    s0, w0, n0, e0 = OBLAST_BBOX
    south, north = max(south, s0), min(north, n0)
    west, east = max(west, w0), min(east, e0)
    if south >= north or west >= east:
        return []
    i1, i2 = int(math.floor((south - s0) / CELL_LAT)), int(math.floor((north - s0) / CELL_LAT))
    j1, j2 = int(math.floor((west - w0) / CELL_LON)), int(math.floor((east - w0) / CELL_LON))
    return [(i, j) for i in range(i1, i2 + 1) for j in range(j1, j2 + 1)]


def _cell_bbox(key):
    i, j = key
    s0, w0, _, _ = OBLAST_BBOX
    return (round(s0 + i * CELL_LAT, 4), round(w0 + j * CELL_LON, 4),
            round(s0 + (i + 1) * CELL_LAT, 4), round(w0 + (j + 1) * CELL_LON, 4))


def _build_query(bbox):
    classes = "|".join(HIGHWAY_CLASSES)
    s, w, n, e = bbox
    return (
        "[out:json][timeout:60];\n"
        'area["ISO3166-2"="RU-NVS"]["admin_level"="4"]->.a;\n'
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
            "ref": tags.get("ref", ""),   # номер дороги, например "Р-254"
            "road_type": ROAD_TYPE_BY_HIGHWAY.get(hw, 1),
            "from_node": nodes[0] if nodes else None,
            "to_node": nodes[-1] if nodes else None,
            "coords": [(p["lat"], p["lon"]) for p in geom],  # [(lat, lon), ...]
        })
    return roads


def _short(text):
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()[:120]


def _fetch(url, bbox):
    resp = requests.post(
        url, data={"data": _build_query(bbox)},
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


def load_cell(key):
    # дороги одной ячейки: из кэша или из Overpass. Бросает исключение при неудаче
    path = os.path.join(CACHE_DIR, f"{key[0]}_{key[1]}.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            pass  # битый файл - качаем заново

    bbox = _cell_bbox(key)
    errors = []
    for url in OVERPASS_URLS:
        try:
            roads = _fetch(url, bbox)
        except (requests.RequestException, ValueError, RuntimeError) as e:
            errors.append(f"{url.split('/')[2]}: {e}")
            continue
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(roads, f, ensure_ascii=False)
        return roads
    raise RuntimeError("; ".join(errors))