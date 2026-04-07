#!/bin/bash
# =============================================================
# run_dev.sh — Starts all services for local development
#
# Opens 4 terminal processes:
#   1. Django API server       → http://localhost:8000
#   2. Celery worker           → processes queued tasks
#   3. Celery Beat scheduler   → triggers gateway_worker every 333ms
#   4. React dev server        → http://localhost:3000
#
# Usage: bash scripts/run_dev.sh
# =============================================================

set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo ""
echo "======================================"
echo "  Symplichain — Starting Dev Servers"
echo "======================================"
echo ""

# Check Redis is running
if ! redis-cli ping > /dev/null 2>&1; then
  echo "ERROR: Redis is not running!"
  echo "  macOS:  brew services start redis"
  echo "  Ubuntu: sudo systemctl start redis"
  exit 1
fi
echo "Redis: OK"

# ── Function to open a new terminal tab/window per OS ──────
open_terminal() {
  local title="$1"
  local cmd="$2"
  if [[ "$OSTYPE" == "darwin"* ]]; then
    osascript -e "tell application \"Terminal\" to do script \"cd '$ROOT_DIR' && $cmd\""
  elif command -v gnome-terminal &>/dev/null; then
    gnome-terminal --title="$title" -- bash -c "cd '$ROOT_DIR' && $cmd; exec bash"
  elif command -v xterm &>/dev/null; then
    xterm -title "$title" -e "cd '$ROOT_DIR' && $cmd" &
  else
    echo "Cannot open new terminal for: $title"
    echo "Run manually: $cmd"
  fi
}

cd "$ROOT_DIR/backend"
source venv/bin/activate
cd "$ROOT_DIR"

echo ""
echo "Starting Django API on http://localhost:8000 ..."
open_terminal "Django API" \
  "cd backend && source venv/bin/activate && python manage.py runserver 0.0.0.0:8000"

sleep 1

echo "Starting Celery worker..."
open_terminal "Celery Worker" \
  "cd backend && source venv/bin/activate && celery -A symplichain worker --loglevel=info"

sleep 1

echo "Starting Celery Beat (schedules gateway_worker every 333ms)..."
open_terminal "Celery Beat" \
  "cd backend && source venv/bin/activate && celery -A symplichain beat --loglevel=info"

sleep 1

echo "Starting React frontend on http://localhost:3000 ..."
open_terminal "React Frontend" \
  "cd frontend && npm start"

echo ""
echo "======================================"
echo "  All services started!"
echo ""
echo "  Frontend  → http://localhost:3000"
echo "  Django    → http://localhost:8000"
echo "  Admin     → http://localhost:8000/admin"
echo "  API docs  → http://localhost:8000/api/health/"
echo ""
echo "  Admin login: admin / (password you set)"
echo "======================================"
echo ""
