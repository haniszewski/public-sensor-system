import json
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, select

from . import models
from .db import SessionLocal

BASE_DIR = Path(__file__).parent

# tables are created by alembic migrations (see migrations/), not here
app = FastAPI(title="Public Sensor System")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


# pages


@app.get("/", include_in_schema=False)
def map_page(request: Request):
    return templates.TemplateResponse(request, "map.html", {"title": "Mapa stacji"})


# api


@app.get("/health")
def health():
    return {"status": "ok"}


# stations as GeoJSON FeatureCollection, ready for Leaflet
@app.get("/api/stations")
def stations(voivodeship: str | None = None):
    q = select(
        models.Station.id,
        models.Station.name,
        models.Station.city,
        models.Station.county,
        models.Station.voivodeship,
        func.ST_AsGeoJSON(models.Station.geom).label("geometry"),
    )
    if voivodeship:
        q = q.where(models.Station.voivodeship == voivodeship.upper())

    with SessionLocal() as s:
        rows = s.execute(q).all()

    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": json.loads(r.geometry),
                "properties": {
                    "id": r.id,
                    "name": r.name,
                    "city": r.city,
                    "county": r.county,
                    "voivodeship": r.voivodeship,
                },
            }
            for r in rows
        ],
    }
