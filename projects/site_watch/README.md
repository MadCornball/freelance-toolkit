# Site Watch

A one-shot JSON availability report for websites you operate or have permission to check.

```sh
python -m projects.site_watch --url https://example.com --timeout 5 --output health.json
```

Repeat `--url` for up to 20 URLs. At most four checks run concurrently. Each request has a timeout (maximum 30 seconds), normal certificate verification and a descriptive User-Agent.
HEAD is attempted first; HTTP 405/501 triggers a GET reading at most 1 KB. Redirects are followed by Python's HTTP handler. HTTP failures and connection errors are recorded; the CLI exits 1 if any site is unhealthy, otherwise 0.

This is not a load tester or proof of full application health. Redirects add requests and each request has its own timeout. Schedule it externally if repeated checks are needed. Do not wrap this operator-controlled tool in an unprotected public endpoint: there is no network allowlist/SSRF boundary.
