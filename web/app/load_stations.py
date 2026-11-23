import json
import sys

from .db import SessionLocal
from .models import Station

# python -m app.load_stations stations.json


with open(sys.argv[1], encoding="utf-8") as f:
    records = json.load(f)

with SessionLocal() as s:
    before = s.query(Station).count()
    for d in records:
        s.merge(Station.from_gios(d))
    s.commit()
    after = s.query(Station).count()

print(f"Loaded {len(records)} stations ({after - before} new, {after} in db)")
