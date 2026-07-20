# PulseAPI — Developer Analytics & Monitoring Platform

A full-stack API analytics dashboard built with **Django**, **MongoDB (PyMongo)**,
**Redis** caching, and a vanilla HTML/CSS/JS frontend with **dark & light themes**.

---

## Tech Stack

| Layer       | Technology                              |
|-------------|------------------------------------------|
| Backend     | Python 3.11, Django 4.2, DRF            |
| Database    | MongoDB 7 via PyMongo (NoSQL)           |
| Caching     | Redis (django-redis) / in-memory fallback |
| Frontend    | HTML5, CSS3 (CSS Variables), Chart.js   |
| DevOps      | Docker, Docker Compose                  |

---

## Features

- 📊 Real-time dashboard — requests over time, status codes, HTTP methods, top endpoints
- 🌙 Dark / Light theme toggle — smooth CSS variable transition
- 🗄️ MongoDB document modelling — flexible schema for API log events
- ⚡ Redis-backed caching on all aggregation endpoints (30s TTL by default), with
  automatic cache invalidation whenever a new event is ingested
- 📡 **Self-monitoring** — `RequestLoggingMiddleware` logs every real request the
  Django app handles into MongoDB automatically. The dashboard reflects genuine
  traffic, not just seeded fake data.
- 🧪 **Demo API + traffic simulator** — `/api/demo/<name>/` is a small API surface
  with realistic variable latency and occasional 4xx/5xx, purely so there's
  something real to generate load against. `python manage.py simulate_traffic`
  sends real HTTP requests at it so you can watch the dashboard update live.
- 🔐 **Secured ingest endpoint** — `/api/ingest/` requires an `X-API-Key` header
  and is rate-limited per IP (60 requests/minute by default).
- ❤️ **Real health check** — `/api/health/` actually pings MongoDB and the cache
  backend rather than returning a hardcoded 200.
- 🔄 Auto-refresh every 30 seconds
- 🐳 Dockerised — one command to run the full stack (Django + MongoDB + Redis)

---

## Quick Start

### Option 1 — Docker Compose (recommended)

```bash
docker compose up --build
```

This starts three containers: `mongo`, `redis`, and `web`, seeds MongoDB with
500 fake historical log events on first boot, and runs the Django dev server.

Visit **http://localhost:8000**

### Generating real traffic (recommended — this is the interesting part)

Seeded data is just fake history so the dashboard isn't empty on first load.
To see the dashboard track **genuinely real** requests, run the traffic
simulator against the running server:

```bash
docker compose exec web python manage.py simulate_traffic --requests 300 --delay 0.05
```

Every one of those requests hits a real Django view (`/api/demo/<name>/`),
gets a real response with real latency, and gets logged into MongoDB
automatically by the self-monitoring middleware — no direct DB writes, no
faking. Refresh the dashboard and watch the numbers move.

### Option 2 — Local (no Docker)

MongoDB must be running locally. Redis is optional — if it's not running,
the app automatically falls back to an in-memory cache.

```bash
# 1. Create and activate a virtual environment (recommended)
python -m venv venv
source venv/bin/activate      # on Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Seed the database with 500 fake log events (optional — just for history)
python manage.py seed_logs --count 500

# 4. Run the dev server
python manage.py runserver
```

In a second terminal, generate real traffic against it:

```bash
python manage.py simulate_traffic --requests 300 --delay 0.05 --host http://localhost:8000
```

Visit **http://localhost:8000**

### Environment variables (optional, for local runs)

| Variable            | Default                        | Purpose                          |
|---------------------|----------------------------------|-----------------------------------|
| `MONGO_URI`         | `mongodb://localhost:27017`     | MongoDB connection string         |
| `MONGO_DB_NAME`      | `pulseapi_db`                  | Database name                     |
| `REDIS_URL`          | *(unset → LocMem fallback)*    | e.g. `redis://localhost:6379/0`   |
| `CACHE_TTL_SECONDS`  | `30`                            | How long aggregates stay cached   |
| `INGEST_API_KEY`     | `dev-ingest-key-change-me`     | Required header value for `/api/ingest/` |
| `DEBUG`              | `True`                          | Django debug mode                 |
| `SECRET_KEY`         | *(dev key, insecure)*          | Set a real value in production    |

---

## API Endpoints

| Method | URL                          | Description                     | Cached |
|--------|-------------------------------|----------------------------------|--------|
| GET    | `/`                           | Dashboard UI                     | —      |
| GET    | `/api/summary/`               | Totals, avg latency, error rate  | ✅ 30s |
| GET    | `/api/requests-over-time/`    | Hourly request counts (24h)      | ✅ 30s |
| GET    | `/api/top-endpoints/`         | Top 8 endpoints by traffic       | ✅ 30s |
| GET    | `/api/status-distribution/`   | Count per HTTP status code       | ✅ 30s |
| GET    | `/api/method-distribution/`   | Count per HTTP method            | ✅ 30s |
| GET    | `/api/recent-logs/`           | Latest 20 log events             | ❌ always fresh |
| POST   | `/api/ingest/`                | Ingest a new log event (requires `X-API-Key`, rate-limited) | invalidates cache |
| GET    | `/api/health/`                | Real health check of Mongo + cache | ❌ |
| GET/POST | `/api/demo/<name>/`         | Demo endpoint for traffic simulation | — |

### Ingest payload example

```bash
curl -X POST http://localhost:8000/api/ingest/ \
  -H "X-API-Key: dev-ingest-key-change-me" \
  -H "Content-Type: application/json" \
  -d '{
    "endpoint": "/api/orders",
    "method": "POST",
    "status": 201,
    "latency_ms": 143.7,
    "ip": "10.0.0.5"
  }'
```

---

## Project Structure

```
pulseapi/
├── analytics/
│   ├── db.py                          # MongoDB singleton helper
│   ├── views.py                       # API views + dashboard view + caching
│   ├── seed.py                        # Fake data generator
│   └── management/
│       └── commands/
│           └── seed_logs.py
├── pulseapi/
│   ├── settings.py
│   └── urls.py
├── templates/
│   └── dashboard.html                 # Full frontend (dark/light theme)
├── static/
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

---

## MongoDB Schema

Collection: `api_logs`

```json
{
  "endpoint":   "/api/users",
  "method":     "GET",
  "status":     200,
  "latency_ms": 134.5,
  "timestamp":  "2026-05-09T10:23:45Z",
  "ip":         "192.168.1.42",
  "user_agent": "Mozilla/5.0"
}
```

No fixed schema enforced — documents are flexible by design (NoSQL advantage).

---

## Known Limitations / Next Steps

- `INGEST_API_KEY` is a single shared secret, not per-client keys or JWT —
  fine for a portfolio project, but a real multi-tenant deployment would
  want per-client credentials and revocation.
- `SECRET_KEY` and `DEBUG=True` are dev defaults — override via environment
  variables before deploying anywhere public.
- Rate limiting is per-process in-memory when Redis isn't configured (LocMem
  cache isn't shared across multiple Django workers) — fine for local/dev,
  but for real multi-worker production use, run with `REDIS_URL` set so the
  rate limit counter is shared correctly across processes.
- No automated tests yet for the aggregation pipelines or middleware.
- The demo API (`/api/demo/<name>/`) and simulator exist to generate
  realistic traffic for demonstration — they're clearly separate from any
  real production traffic and are meant to be described as such in an
  interview, not implied to be real customer usage.

---

Built by **Aditi Sharma** — [github.com/aditii39](https://github.com/aditii39)
