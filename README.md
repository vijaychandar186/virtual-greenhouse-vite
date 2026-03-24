# Virtual Greenhouse

A live greenhouse monitoring dashboard. Define sensor schemas, push readings via a REST API, and visualise everything in a clean Vue frontend.

## Stack

| Layer | Tech |
|-------|------|
| Backend | Python / Flask, SQLite |
| Frontend | Vue 3 + Vite + TypeScript + Tailwind CSS v4 |
| State | Pinia |
| Charts | Chart.js |

---

## Development

### 1 — Backend (Flask API)

```bash
# copy and fill in env vars
cp .env.example .env

# install Python deps and start Flask on :5000
uv run python main.py
```

### 2 — Frontend (Vite dev server)

```bash
cd frontend
pnpm install   # first time only
pnpm dev       # starts on http://localhost:5173
```

The Vite dev server proxies `/api/*` and `/sensor_status/*` to Flask at `:5000`, so session cookies work seamlessly.

Open **http://localhost:5173** in your browser.

---

## Production build

```bash
cd frontend && pnpm build
# built files land in frontend/dist/
```

Flask then serves the SPA automatically — `src/app.py` has a catch-all route that returns `frontend/dist/index.html` for any unmatched path.

```bash
uv run python main.py   # visit http://localhost:5000
```

---

## Environment variables

Copy `.env.example` to `.env`:

| Variable | Description |
|----------|-------------|
| `SECRET_KEY` | Flask session secret |
| `SENSOR_INGEST_TOKEN` | Global API token for the data simulator |
| `TWILIO_*` | Optional — SMS alerts via Twilio |

---

## API

All frontend data flows through `/api/spa/*` (session auth) and `/api/*` (API-key auth for devices).

Key ingest endpoint:

```bash
curl -X POST http://localhost:5000/api/ingest \
  -H "X-API-Key: <your-key>" \
  -H "Content-Type: application/json" \
  -d '{"device_id":"sensor-01","schema":"climate_v1","data":{"temperature_c":24.5,"humidity_pct":65}}'
```

Get your API key from **Settings** inside the app.

---

## Testing

```bash
uv run python -m unittest discover -s test -p "test_*.py"
```

## Notifications (optional Twilio SMS)

Set the four `TWILIO_*` env vars in `.env`. Alert rules created in the app will trigger SMS messages when a sensor value crosses a threshold.
