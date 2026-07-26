#!/bin/sh
set -e

echo "Waiting for Postgres..."
python - << 'PYEOF'
import time
import psycopg2
import os

url = os.environ.get("SYNC_DATABASE_URL", "postgresql://chatbot:chatbot@postgres:5432/chatbot")
for attempt in range(30):
    try:
        psycopg2.connect(url).close()
        print("Postgres is up.")
        break
    except Exception as exc:  # noqa: BLE001
        print(f"Postgres not ready yet ({attempt+1}/30): {exc}")
        time.sleep(2)
else:
    raise SystemExit("Postgres never became available")
PYEOF

echo "Initializing schema..."
python -m app.db_init

echo "Starting API server..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
