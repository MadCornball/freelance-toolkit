# Booking API

A local WSGI + SQLite demo of interval-based bookings. Each transaction checks for overlap before inserting; concurrent requests for the same interval cannot both succeed.

```sh
python -m projects.booking_api --db bookings.sqlite3 --port 8002
```

Open `http://127.0.0.1:8002/services` to see services and durations (minutes).

```sh
curl -X POST http://127.0.0.1:8002/bookings -H "Content-Type: application/json" -d '{"service":"consultation","customer":"Example Client","starts_at":"2030-01-01T10:00:00+00:00"}'
```

PowerShell alternative:

```powershell
Invoke-RestMethod http://127.0.0.1:8002/bookings -Method Post -ContentType application/json -Body '{"service":"consultation","customer":"Example Client","starts_at":"2030-01-01T10:00:00+00:00"}'
```

- `GET /health`: 200 status.
- `GET /services`: 200 services.
- `POST /bookings`: 201 created, 409 overlap, 400 invalid input.
- ISO timestamps require a timezone and are normalized to UTC. Adjacent intervals are allowed.
- Body limit: 8 KB. Database queries are parameterized. No public customer-list endpoint.

**Demo limits:** one shared calendar, no cancellation UI, authentication, email or payment. Dates need not be in the future (useful for deterministic tests). Bound to loopback only; do not expose the standard-library development server to the internet. SQLite files are ignored by Git.
