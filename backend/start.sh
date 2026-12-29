#!/bin/sh
# Update the tables, add sample data if DEMO_PASSWORD is set, then start the API.
set -e
alembic upgrade head
if [ -n "$DEMO_PASSWORD" ]; then
  python -m app.seed
fi
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
