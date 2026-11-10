"""Pobiera bieżące pomiary ze stacji GIOŚ w województwie opolskim i zapisuje je do JSON."""
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

API = "https://api.gios.gov.pl/pjp-api/v1/rest"
WOJ = "OPOLSKIE"
OUT_DIR = Path(__file__).parent / "temp" / "res"


def get(path):
    return requests.get(f"{API}/{path}", params={"size": 500}, timeout=30).json()


rows = []
for st in get("station/findAll")["Lista stacji pomiarowych"]:
    if st["Województwo"] != WOJ:
        continue
    for sensor in get(f"station/sensors/{st['Identyfikator stacji']}")["Lista stanowisk pomiarowych dla podanej stacji"]:
        for m in get(f"data/getData/{sensor['Identyfikator stanowiska']}").get("Lista danych pomiarowych", []):
            rows.append({
                "station_id": st["Identyfikator stacji"],
                "station": st["Nazwa stacji"],
                "lat": float(st["WGS84 φ N"]),
                "lon": float(st["WGS84 λ E"]),
                "param": sensor["Wskaźnik - kod"],
                "time": m["Data"],
                "value": m["Wartość"],
            })

OUT_DIR.mkdir(parents=True, exist_ok=True)
now = datetime.now(ZoneInfo("Europe/Warsaw"))  # GIOŚ podaje czas polski
out = OUT_DIR / f"gios_{WOJ.lower()}_{now:%Y%m%d_%H%M}.json"
with open(out, "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=1)
print(f"Zapisano {len(rows)} pomiarów do {out}")
