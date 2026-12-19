import json
import requests

#Коды RU-XXX у некоторых субъектов в OSM нет (или их присвоение спорно);
#такие регионы Overpass вернёт без тега ISO3166-2 - они отфильтруются.
#Для учебного проекта это нормально: в отчёте пишем "регионы с кодом ISO 3166-2 в OSM".
QUERY = (
    "[out:json][timeout:180];\n"
    'area["ISO3166-1"="RU"]->.c;\n'
    'rel(area.c)["admin_level"="4"]["boundary"="administrative"];\n'
    "out tags bb;"
)

resp = requests.post("https://overpass-api.de/api/interpreter",
                     data={"data": QUERY},
                     headers={"User-Agent": "KSODD-student-project/0.1"},
                     timeout=(40, 180))
resp.raise_for_status()
data = resp.json()

regions = []
seen = set()
for el in data.get("elements", []):
    tags = el.get("tags", {})
    code = tags.get("ISO3166-2", "")
    name = tags.get("name", "")
    bb = el.get("bounds")
    if not code.startswith("RU-") or not name or not bb or code in seen:
        continue
    seen.add(code)
    regions.append({
        "code": code,
        "name": name,
        "bbox": (round(bb["minlat"], 4), round(bb["minlon"], 4),
                 round(bb["maxlat"], 4), round(bb["maxlon"], 4)),
    })

regions.sort(key=lambda r: r["name"])
with open("regions.json", "w", encoding="utf-8") as f:
    json.dump(regions, f, ensure_ascii=False, indent=1)
print(f"Сохранено регионов: {len(regions)}")