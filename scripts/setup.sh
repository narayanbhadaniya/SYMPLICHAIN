#!/bin/bash
# =============================================================
# setup.sh — Run this ONCE to set up the project locally
# Usage: bash scripts/setup.sh
# =============================================================

set -e  # stop on any error

echo ""
echo "======================================"
echo "  Symplichain — Local Setup"
echo "======================================"
echo ""

# ── Check prerequisites ────────────────────────────────────
echo "Checking prerequisites..."

command -v python3 >/dev/null 2>&1 || { echo "ERROR: python3 not found. Install Python 3.11+"; exit 1; }
command -v node    >/dev/null 2>&1 || { echo "ERROR: node not found. Install Node.js 18+"; exit 1; }
command -v redis-cli >/dev/null 2>&1 || { echo "WARNING: redis-cli not found. Install Redis and make sure it's running."; }

echo "Python: $(python3 --version)"
echo "Node:   $(node --version)"
echo ""

# ── Backend setup ──────────────────────────────────────────
echo "Setting up Django backend..."

cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python packages
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet

# Copy env file
if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created backend/.env from .env.example"
  echo "  --> Open backend/.env and update values if needed"
fi

# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser for Django admin
echo ""
echo "Creating Django admin superuser..."
python manage.py createsuperuser --noinput \
  --username admin \
  --email admin@symplichain.com 2>/dev/null || echo "(superuser already exists)"

# Load static files
python manage.py collectstatic --noinput --quiet

cd ..

echo ""
echo "Backend ready."
echo ""

# ── Frontend setup ─────────────────────────────────────────
echo "Setting up React frontend..."

cd frontend
npm install --silent
cd ..

echo ""
echo "Frontend ready."
echo ""

# ── Done ───────────────────────────────────────────────────
echo "======================================"
echo "  Setup complete!"
echo ""
echo "  Next: run  bash scripts/run_dev.sh"
echo "======================================"
echo ""
