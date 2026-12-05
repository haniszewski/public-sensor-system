import os
from datetime import datetime, timedelta, timezone

import requests
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from .db import SessionLocal
from .models import Measurement, Sensor

API = os.environ.get("GIOS_API_URL", "https://api.gios.gov.pl/pjp-api/v1/rest").rstrip("/")
GIOS_ARCHIVE_TZ = timezone(timedelta(hours=2))
MAX_SPAN = timedelta(days=366)  # API limit per request
DEFAULT_CHUNK = timedelta(days=30)  # smaller requests, less timeouts
PAGE_SIZE = 500
INSERT_BATCH = 5000

_http = requests.Session()


def _fmt(dt: datetime) -> str:
    return dt.astimezone(GIOS_ARCHIVE_TZ).strftime("%Y-%m-%d %H:%M")


# raw data of one sensor, all pages
def fetch_sensor_data(sensor_id: int, start: datetime, end: datetime, chunk: timedelta = DEFAULT_CHUNK) -> list[dict]:
    chunk = min(chunk, MAX_SPAN)
    rows: list[dict] = []
    chunk_start = start
    while chunk_start < end:
        chunk_end = min(chunk_start + chunk, end)
        page, total = 0, 1
        while page < total:
            r = _http.get(
                f"{API}/archivalData/getDataBySensor/{sensor_id}",
                params={"dateFrom": _fmt(chunk_start), "dateTo": _fmt(chunk_end), "size": PAGE_SIZE, "page": page},
                timeout=30,
            )
            r.raise_for_status()
            body = r.json()
            rows.extend(body.get("Lista archiwalnych wyników pomiarów", []))
            if page == 0:
                total = body.get("totalPages", 1)
            page += 1
        chunk_start = chunk_end
    return rows


# start..end or lookback, end = now, naive = utc
def load_measurements(
    *,
    start: datetime | None = None,
    end: datetime | None = None,
    lookback: timedelta | None = None,
    sensor_ids: list[int] | None = None,
    chunk: timedelta = DEFAULT_CHUNK,
) -> int:
    if (start is None) == (lookback is None):
        raise ValueError("give either start or lookback")

    end = _aware(end) if end else datetime.now(timezone.utc)
    start = _aware(start) if start else end - lookback
    if start >= end:
        raise ValueError("start must be before end")

    with SessionLocal() as s:
        if sensor_ids is None:
            sensor_ids = list(s.scalars(select(Sensor.id).where(Sensor.is_manual.is_(False))))

        total = 0
        for sid in sensor_ids:
            try:
                data = fetch_sensor_data(sid, start, end, chunk)
            except requests.RequestException as e:
                print(f"sensor {sid}: fetch failed: {e}", flush=True)
                continue

            values = {}  # dedupe by ts, last wins
            for d in data:
                ts = datetime.fromisoformat(d["Data"]).replace(tzinfo=GIOS_ARCHIVE_TZ)
                values[ts] = {"sensor_id": sid, "ts": ts, "value": d["Wartość"]}
            if not values:
                continue

            rows = list(values.values())
            for i in range(0, len(rows), INSERT_BATCH):  # stay under pg's 65535 bind params
                stmt = insert(Measurement).values(rows[i : i + INSERT_BATCH])
                stmt = stmt.on_conflict_do_update(
                    index_elements=[Measurement.sensor_id, Measurement.ts],
                    set_={"value": stmt.excluded.value, "fetched_at": func.now()},
                )
                s.execute(stmt)
            s.commit()
            total += len(values)

    return total


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


# python -m app.measurements --days 2
# python -m app.measurements --hours 6
# python -m app.measurements --days 90 --chunk-days 7
# python -m app.measurements --from 2026-11-01 --to 2026-11-15 --sensors 52 53
if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--days", type=float, help="how many days back")
    p.add_argument("--hours", type=float, help="how many hours back")
    p.add_argument("--chunk-days", type=float, default=DEFAULT_CHUNK.days, help="days per api request")
    p.add_argument("--from", dest="start", type=datetime.fromisoformat)
    p.add_argument("--to", dest="end", type=datetime.fromisoformat)
    p.add_argument("--sensors", type=int, nargs="+", help="sensor ids, default all in db")
    a = p.parse_args()

    n = load_measurements(
        start=a.start,
        end=a.end,
        lookback=timedelta(days=a.days or 0, hours=a.hours or 0) if (a.days or a.hours) else None,
        sensor_ids=a.sensors,
        chunk=timedelta(days=a.chunk_days),
    )
    print(f"Loaded {n} measurements")
