#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
if ! .venv/bin/python -c 'import fastapi,uvicorn,sklearn,numpy,pydantic,httpx,tzdata' >/dev/null 2>&1; then
  .venv/bin/python -m pip install -r backend/requirements.txt
fi
echo "FIDERVUE: open http://127.0.0.1:8000 once the server starts."
cd backend
exec ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
