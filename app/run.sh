#!/bin/sh
# Start backend (:8000) and frontend (:5173). Open http://localhost:5173
cd "$(dirname "$0")/.."
[ -d app/frontend/node_modules ] || (cd app/frontend && npm install)
.venv/bin/uvicorn app.backend.main:app --port 8000 &
BE=$!
trap 'kill $BE' EXIT INT TERM
cd app/frontend && npm run dev
