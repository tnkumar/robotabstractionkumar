#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
WEBOTS_PROJECT_DIR="$(cd "$ROOT_DIR/.." && pwd)"
WEBOTS_WORLD="$WEBOTS_PROJECT_DIR/worlds/two_tiagopp_api.wbt"
WEBOTS_COMMAND_FILE="${WEBOTS_COMMAND_FILE:-/tmp/tiagopp_webots_commands.json}"
APP_CMD="${APP_CMD:-}"

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is required but not installed."
  exit 1
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "npm is required but not installed."
  exit 1
fi

if [ ! -d "$BACKEND_DIR/.venv" ]; then
  python3 -m venv "$BACKEND_DIR/.venv"
fi

source "$BACKEND_DIR/.venv/bin/activate"
python -m pip install --upgrade pip >/dev/null
python -m pip install -r "$BACKEND_DIR/requirements.txt"

npm --prefix "$FRONTEND_DIR" install

cleanup() {
  kill "$BACKEND_PID" "$FRONTEND_PID" >/dev/null 2>&1 || true
  if [ -n "${APP_PID:-}" ]; then
    kill "$APP_PID" >/dev/null 2>&1 || true
  fi
}
trap cleanup EXIT INT TERM

export WEBOTS_COMMAND_FILE

echo "Starting FastAPI backend on http://127.0.0.1:8000"
WEBOTS_COMMAND_FILE="$WEBOTS_COMMAND_FILE" python -m uvicorn main:app --host 0.0.0.0 --port 8000 --app-dir "$BACKEND_DIR" &
BACKEND_PID=$!

echo "Starting React frontend on http://127.0.0.1:5173"
npm --prefix "$FRONTEND_DIR" run dev &
FRONTEND_PID=$!

if [ -z "$APP_CMD" ] && command -v webots >/dev/null 2>&1; then
  APP_CMD="webots \"$WEBOTS_WORLD\""
fi

if [ -n "$APP_CMD" ]; then
  echo "Starting application command: $APP_CMD"
  WEBOTS_COMMAND_FILE="$WEBOTS_COMMAND_FILE" bash -lc "$APP_CMD" &
  APP_PID=$!
else
  echo "No APP_CMD provided and 'webots' command not found."
  echo "Skipping application launch. You can still run frontend/backend."
fi

if command -v open >/dev/null 2>&1; then
  # On macOS, open the React UI automatically.
  open "http://127.0.0.1:5173" >/dev/null 2>&1 || true
fi

echo "Backend and frontend are running. Press Ctrl+C to stop."
wait
