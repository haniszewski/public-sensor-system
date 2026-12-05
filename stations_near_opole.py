import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests

API = "https://api.gios.gov.pl/pjp-api/v1/rest"
OPOLE = (17.9226, 50.6681)  # Opole
RADIUS_KM = 102
OUT_DIR = Path(__file__).parent / "temp" / "res"

data = requests.get(f"{API}/station/findAll", params={"size": 500}, timeout=30).json()
df = pd.DataFrame(data["Lista stacji pomiarowych"])
df["lat"] = df["WGS84 φ N"].astype(float)
df["lon"] = df["WGS84 λ E"].astype(float)

stations = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df["lon"], df["lat"]), crs="EPSG:4326")
opole = gpd.GeoSeries.from_xy([OPOLE[0]], [OPOLE[1]], crs="EPSG:4326")

# to EPSG:2180
stations_m = stations.to_crs("EPSG:2180")
opole_m = opole.to_crs("EPSG:2180").iloc[0]
stations["dist_km"] = (stations_m.distance(opole_m) / 1000).round(1)

near = stations[stations["dist_km"] <= RADIUS_KM].sort_values("dist_km")

print(f"Stations within {RADIUS_KM} km of Opole: {len(near)} / {len(stations)}")
print(near.groupby("Województwo").size().sort_values(ascending=False).to_string())
print()
print(near[["Nazwa stacji", "Województwo", "dist_km"]].head(15).to_string(index=False))

records = near.drop(columns=["lat", "lon", "geometry"])
records = records.astype(object).where(records.notna(), None).to_dict(orient="records")  # NaN -> null

OUT_DIR.mkdir(parents=True, exist_ok=True)
out = OUT_DIR / "stations_near_opole.json"
with open(out, "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False, indent=1)
print(f"\nSaved {len(records)} stations to {out}")
