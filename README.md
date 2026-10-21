# Gated Community ANPR — Backend

Flask + PostgreSQL backend for the number-plate recognition and visitor
management system.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# then edit .env and set DATABASE_URL to your Neon Postgres connection string
```

Without a `DATABASE_URL` set, the app falls back to a local SQLite file
(`dev.db`) so you can run it immediately without a Postgres instance —
useful for first testing the Flutter apps against it.

Create the tables:

```bash
python3 -c "from app import create_app, db; app = create_app(); app.app_context().push(); db.create_all()"
```

Run it:

```bash
python3 run.py
```

Server runs on `http://0.0.0.0:5000`. From a phone on the same network,
use your PC's LAN IP (e.g. `http://192.168.1.50:5000`) as the base URL
in the Flutter apps.

## Security

Every `/api/*` route except `/api/health` requires an `X-API-Key` header that
matches the `API_KEY` environment variable (`app/security.py`). In the Flutter
app, enter the key under Settings.

`app/security.py` also sends a Telegram alert when someone:
- calls the API without a key or with a wrong key (and on 5+ wrong keys in 5 min),
- probes for `.env`, `phpmyadmin`, `wp-login`, etc.,
- sends SQL-injection / path-traversal style payloads,
- deletes a resident.

Set `API_KEY`, `TG_TOKEN`, `TG_CHAT_ID` and `SECRET_KEY` (see `.env.example`).

## Deploying on Render

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn run:app --workers 1 --threads 4`
  (keep one worker so the overstay scheduler runs only once)
- Environment: `DATABASE_URL`, `SECRET_KEY`, `API_KEY`, `TG_TOKEN`, `TG_CHAT_ID`
- Use the `https://` Render URL as the base URL in the app.

## Core concepts

- **Plate matching** is normalized (spaces/punctuation stripped, uppercased)
  and format-agnostic — it works with any country's plate layout. A small
  edit-distance fallback also catches minor OCR misreads (one character off)
  on plates 5+ characters long.
- **Direction (in/out)** is inferred automatically: the first time a plate
  is ever seen it's "in", and each scan after that alternates relative to
  that plate's own last scan — no manual in/out selection needed.
- **Visitor passes** last 48 hours from approval (`VISITOR_PASS_HOURS` in
  `.env`). A background job (`app/jobs.py`, runs every
  `OVERSTAY_CHECK_INTERVAL_MINUTES`) flags any visitor whose pass expired
  without a matching "out" scan, and raises an alert.
- **Unmatched plates** are logged and immediately raise an alert for the
  main device.

## API reference

### Scanning
- `POST /api/scan` — body: `{ "plate": "ABC 1234", "device_id": "gate-1" }`
  Returns `match_type` (`resident` | `visitor` | `unmatched`), `direction`
  (`in` | `out`), and the matched record if any.

### Residents
- `GET /api/residents?q=search` — list/search
- `POST /api/residents` — body: `{ plate, name, phone, address }`
- `GET /api/residents/<id>`
- `PATCH /api/residents/<id>`
- `DELETE /api/residents/<id>`

### Visitors
- `GET /api/visitors?status=active` — list, optional status filter
  (`active` | `departed` | `expired` | `overstayed`)
- `POST /api/visitors` — body:
  `{ plate, visitor_name, visitor_phone, visiting_resident_id, approved_by }`
  (called by the main device after the guard phones the house)
- `GET /api/visitors/<id>`
- `PATCH /api/visitors/<id>` — body: `{ "status": "departed" }` for a manual override

### Alerts
- `GET /api/alerts?resolved=false` — list alerts
- `POST /api/alerts/<id>/resolve` — mark an alert resolved

### Logs
- `GET /api/logs?plate=&direction=&match_type=&from=&to=&page=&per_page=`
  Paginated scan history for the "all cars in and out" log.

## Next steps (not built yet)
- Firebase Cloud Messaging integration so alerts push to the main device
  instead of/in addition to being polled from `/api/alerts`
- Per-guard login with expiring tokens (the shared API key below is a first layer)
- Deployment (Render/Railway/Fly.io all work fine for a small Flask app)
