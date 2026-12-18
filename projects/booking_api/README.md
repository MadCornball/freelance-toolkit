# Booking Desk / API

A runnable appointment application with a month calendar, service selection, available slots, booking receipts and an administrator workspace for moving/cancelling appointments. The local backend uses WSGI + SQLite; each mutation checks for overlap within a transaction.

[Try the interactive browser preview](https://madcornball.github.io/freelance-toolkit/projects/booking_api/ui/)

## Local application

```sh
python -m projects.booking_api --db bookings.sqlite3 --port 8002
```

Open `http://127.0.0.1:8002/`. The server prints a randomly generated **administrator key**. Enter it in the manager workspace to list, move and cancel appointments. Alternatively set `BOOKING_ADMIN_TOKEN` (at least 24 characters) in your environment before launching. Keep the key private; it is never persisted in the browser. Locking the workspace clears it from memory.

Business rules: Monday–Friday, 09:00–17:00 **UTC**, starts every 30 minutes, next 90 days. A 60-minute service must finish by 17:00. UTC is explicit, not an inferred local timezone. Availability is anonymous and exposes no client names. SQLite persists records between server restarts. Existing version-one databases gain status/token-hash columns without deleting rows; old rows can be managed by an administrator.

## API

Open `http://127.0.0.1:8002/services` to see services and durations (minutes). Replace the sample date below with an available future weekday within 90 days.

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
- `POST /api/bookings`: same booking operation used by the UI.
- `GET /api/availability?date=YYYY-MM-DD&service=consultation`: free UTC start times.
- `POST /api/bookings/{id}/cancel`: JSON `{"management_token":"TOKEN_FROM_RECEIPT"}`; only the token holder can cancel this booking.
- `GET /api/admin/bookings`: most recent 200 records, including cancelled; requires `Authorization: Bearer YOUR_ADMIN_KEY`.
- `POST /api/admin/bookings/{id}/cancel`: JSON `{}`, same administrator authorization.
- `POST /api/admin/bookings/{id}/reschedule`: JSON `{"starts_at":"ISO_TIMESTAMP"}`, same authorization. Conflicts roll back without moving the original appointment.
- ISO timestamps require a timezone and are normalized to UTC. Adjacent intervals are allowed.
- Body limit: 8 KB. Database queries are parameterized. No public customer-list endpoint. Administrator responses omit cancellation-token hashes.

The creation response contains a random private `management_token`, also included in the downloaded receipt. Only a hash is stored in SQLite. If you close the browser, the receipt token can still cancel through the API. Losing it requires an administrator's help.

## Browser preview

The GitHub Pages preview is an intentionally separate adapter: appointments are saved in **localStorage on that device only**. Its demo manager is open for those fictional records and is not an authorization system. It makes no real appointments. Use fictional names. Clear site data to reset the preview.

## Limits

One shared calendar, fixed services/business hours, no email, payment, multiple staff roles or customer login. The random administrator key changes on restart unless supplied through the environment. There is no automatic deletion/retention process. Bound to loopback only; do not expose the standard-library development server publicly. Before real deployment follow [SECURITY.md](../../SECURITY.md), including HTTPS, rate limits and operational controls. SQLite files are ignored by Git.
