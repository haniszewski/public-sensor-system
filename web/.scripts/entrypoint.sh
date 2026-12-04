#!/bin/sh
set -e

alembic upgrade head

python -m app.load_stations data/stations.json

exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips="*"
