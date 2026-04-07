# Symplichain — Hackathon Project

A full working implementation of the Symplichain hackathon challenge covering:
- **Part 1**: Rate-limited API gateway (≤3 req/sec, fair round-robin queue)
- **Part 3**: GitHub Actions CI/CD for staging + production

---

## Project Structure

```
symplichain/
├── .github/workflows/
│   ├── deploy-staging.yml      # Auto-deploys on push to staging branch
│   └── deploy-production.yml   # Auto-deploys on push to main branch
├── backend/                    # Django + Celery + Redis
│   ├── symplichain/            # Django project settings
│   ├── gateway/                # Rate limiting app
│   │   ├── models.py           # APIRequest model
│   │   ├── rate_limiter.py     # Token bucket + fair scheduler
│   │   ├── tasks.py            # Celery gateway worker
│   │   ├── views.py            # REST API endpoints
│   │   └── urls.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/                   # React dashboard
│   └── src/App.js              # Live queue monitor UI
├── nginx/
│   ├── symplichain.conf        # Nginx reverse proxy config
│   └── gunicorn.service        # Systemd service for EC2
└── scripts/
    ├── setup.sh                # One-time setup
    └── run_dev.sh              # Start all dev servers
```

---

## Prerequisites

Install these before running:

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.11+ | https://python.org |
| Node.js | 18+ | https://nodejs.org |
| Redis | 7+ | `brew install redis` (macOS) or `sudo apt install redis` (Ubuntu) |

---

## Quick Start (Local Dev)

```bash
# 1. Clone / extract the project
cd symplichain

# 2. One-time setup (creates venv, installs packages, runs migrations)
bash scripts/setup.sh

# 3. Start all services (Django + Celery + Celery Beat + React)
bash scripts/run_dev.sh
```

Then open **http://localhost:3000** — you'll see the live gateway dashboard.

---

## Running Services Manually

If the auto-terminal script doesn't work on your OS, open 4 separate terminals:

**Terminal 1 — Django API**
```bash
cd backend
source venv/bin/activate
python manage.py runserver
```

**Terminal 2 — Celery Worker**
```bash
cd backend
source venv/bin/activate
celery -A symplichain worker --loglevel=info
```

**Terminal 3 — Celery Beat** (fires gateway_worker every 333ms)
```bash
cd backend
source venv/bin/activate
celery -A symplichain beat --loglevel=info
```

**Terminal 4 — React Frontend**
```bash
cd frontend
npm start
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health/` | Health check |
| POST | `/api/submit/` | Submit a request to the queue |
| GET | `/api/status/<id>/` | Poll status of a request |
| GET | `/api/queue/` | Live queue depths per customer |

### Example: Submit a request
```bash
curl -X POST http://localhost:8000/api/submit/ \
  -H "Content-Type: application/json" \
  -d '{"customer_id": "customer_1", "data": {"shipment_id": "SHP-001"}}'
```

### Example: Check status
```bash
curl http://localhost:8000/api/status/1/
```

---

## How the Rate Limiter Works

1. Customer POSTs to `/api/submit/` → request saved to DB + pushed to Redis sorted set
2. Celery Beat fires `gateway_worker` every **333ms** (= 3x per second)
3. Worker checks **Token Bucket** in Redis — if no token, skips tick
4. Worker picks next request via **round-robin** across customers (fairness)
5. Calls external API — on failure, retries with exponential backoff (2s → 4s → 8s)
6. Result written back to PostgreSQL

---

## CI/CD Setup (GitHub Actions)

Add these secrets to your GitHub repo (Settings → Secrets → Actions):

```
STAGING_EC2_HOST
PROD_EC2_HOST
EC2_USER
EC2_SSH_KEY
AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY
STAGING_S3_BUCKET
PROD_S3_BUCKET
STAGING_CF_DISTRIBUTION_ID
PROD_CF_DISTRIBUTION_ID
DJANGO_SECRET_KEY
```

Then:
- Push to `staging` branch → auto-deploys to staging
- Push to `main` branch → auto-deploys to production

---

## Django Admin

Visit **http://localhost:8000/admin** — login with `admin` / your superuser password.

You can see all queued/completed/failed API requests in the `APIRequest` table.
# SYMPLICHAIN
