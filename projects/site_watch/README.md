# Site Watch

A one-shot JSON availability report for websites you operate or have permission to check.

[Open the simulated workspace](https://madcornball.github.io/freelance-toolkit/projects/site_watch/ui/)

## Local monitoring workspace

```sh
python -m projects.site_watch.web --allow-host example.com --allow-host example.org --db site-watch.sqlite3 --port 8003
```

Open `http://127.0.0.1:8003/` and unlock using the private key printed at startup.
You may provide `SITE_WATCH_TOKEN` (at least 24 characters) through your environment
instead. The key stays in browser memory; Lock clears the history view and key.

The workspace adds:

- 1–5 distinct URLs per run, at most four parallel requests.
- Exact operator-configured hostname allowlist; standard HTTP(S) ports only.
- Rejection of credentials, URL query strings/fragments and private/non-global DNS destinations.
- Redirect validation against the same policy, with a bounded redirect count.
- Maximum 10-second per-request timeout and one run at a time, at least 30 seconds apart.
- SQLite persistence of the latest **100 runs**; older runs are pruned automatically.
- Selected-run details, median response time, per-target observed success ratios, JSON history and CSV reports.

An observed success ratio is not continuous uptime or an SLA. DNS resolution is
outside the HTTP timeout; redirects and fallback add requests. This is manual,
one-shot monitoring, without scheduled jobs, email alerts or a background daemon.

## Browser preview

The GitHub Pages workspace **simulates responses and never contacts the targets**.
Its localStorage history is explicitly labeled `simulated`; the Python app's
records are labeled `local-http`. Do not interpret preview results as real site
health. The preview sends no credentials or monitoring requests.

## Original CLI

```sh
python -m projects.site_watch --url https://example.com --timeout 5 --output health.json
```

Repeat `--url` for up to 20 URLs. At most four checks run concurrently. Each request has a timeout (maximum 30 seconds), normal certificate verification and a descriptive User-Agent.
HEAD is attempted first; HTTP 405/501 triggers a GET reading at most 1 KB. Redirects are followed by Python's HTTP handler. HTTP failures and connection errors are recorded; the CLI exits 1 if any site is unhealthy, otherwise 0.

This is not a load tester or proof of full application health. Redirects add requests and each request has its own timeout. Schedule it externally if repeated checks are needed. Do not wrap this operator-controlled tool in an unprotected public endpoint: there is no network allowlist/SSRF boundary.

That last warning applies to the original operator-only CLI. The new web
workspace has explicit hostname/DNS/redirect restrictions and key authentication,
but still binds loopback only. It is **not** a production-grade SSRF proxy: DNS
rebinding/connection pinning, host validation, HTTPS and operational isolation
require further work before any public deployment. See [SECURITY.md](../../SECURITY.md).
