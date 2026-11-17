import json

from fastapi import FastAPI
from sqlalchemy import func, select

from . import models
from .db import SessionLocal

# tables are created by alembic migrations (see migrations/), not here
app = FastAPI(title="Public Sensor System")


@app.get("/health")
def health():
    return {"status": "ok"}


# stations as GeoJSON FeatureCollection, ready for Leaflet
@app.get("/api/stations")
def stations(voivodeship: str = "OPOLSKIE"):
    q = select(
        models.Station.id,
        models.Station.name,
        models.Station.city,
        models.Station.county,
        func.ST_AsGeoJSON(models.Station.geom).label("geometry"),
    ).where(models.Station.voivodeship == voivodeship.upper())
    with SessionLocal() as s:
        rows = s.execute(q).all()
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": json.loads(r.geometry),
                "properties": {"id": r.id, "name": r.name, "city": r.city, "county": r.county},
            }
            for r in rows
        ],
    }
