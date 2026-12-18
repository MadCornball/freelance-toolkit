# Security boundaries

These are portfolio applications, not an audited production platform.

## Local Python applications

- Development servers bind **127.0.0.1**, not the public network. Do not change this without a production deployment/security review.
- JSON mutation requests reject cross-origin browser requests; no permissive CORS is enabled. Responses include a restrictive CSP and no-store caching.
- Price uploads are processed in memory: 2 MB per file, 10,000 data rows, 30 columns. XLSX expanded ZIP contents are limited to 20 MB/200 entries. Formula cells are rejected; XML protections require `defusedxml`.
- Booking client details can only be listed through administrator endpoints. The administrator bearer key is generated at launch or read from `BOOKING_ADMIN_TOKEN` (minimum 24 characters). Never commit it or paste it into a public demo.
- Customer cancellation uses a random per-booking token; only its SHA-256 hash is stored in SQLite. The token is returned once at creation and can be downloaded in the receipt. Treat the receipt as private.
- The manager key is held in browser memory, not localStorage. Locking clears it. SQLite writes use parameterized queries and transactions; canceled bookings are retained for the local manager.
- There is no authentication system for multiple staff accounts, password recovery, rate limiting, email, payment integration or backup service. These must be designed before real public use.

## GitHub Pages previews

- Price Audit preview processes CSV in the browser. Excel support belongs to the Python application; there is no uploaded-file backend on Pages.
- Booking preview stores fictional records in the visitor's localStorage. Its demo manager is intentionally open for those local records. It does **not** call the protected Python API or make real appointments.
- Browser demo cancellation tokens are demonstration values, not an authorization boundary between users. LocalStorage is not suitable for real client records. Use only fictional names.
- Scripts are served with the project; there are no third-party analytics or CDN dependencies.

Before production use: HTTPS/reverse proxy, DNS-rebinding/host validation, secure operational credentials, rate limits, request/resource controls, audit logging, backups, privacy/retention policy and application-specific access roles are required.

## Expanded document, monitoring and analytics tools

- Quote Studio stores one document draft in localStorage only on explicit save. User text is escaped in HTML exports and the sandboxed preview has no scripts. JSON/HTML/PDF exports contain entered client information; handle them accordingly. No remote PDF service is used.
- Site Watch's local workspace requires a private key and exact hostname allowlist. DNS responses and redirect targets are checked; non-global IPs are refused. There is no DNS-to-socket pinning, so keep it loopback-only and use trusted operator-selected hostnames. The CLI remains an operator-only tool, not a safe public fetch API.
- The local monitor limits runs to five targets, four workers, ten seconds per HTTP request, three redirect repetitions and a 30-second run cooldown. DNS and redirect chains can make a run longer than one timeout. Latest 100 run records are retained. Credentials/query strings are disallowed in target URLs.
- Public monitoring previews simulate all checks. Do not use them as evidence of availability.
- Sales Lens never uploads CSV data. Large reports are bounded by row/file size and a 366-day reporting window. Safe CSV export escapes formula-like text; no financial/tax correctness beyond the documented arithmetic is implied.
