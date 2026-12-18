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
