# Freelance Toolkit

Five small, runnable business-software demos by **Vladyslav Hlushko / MadCornball**.
Built to demonstrate data validation, backend transactions, precise money calculations and usable interfaces—not to represent paid client work.

[Portfolio & demos](https://madcornball.github.io/freelance-toolkit/) · [GitHub profile](https://github.com/MadCornball)

## Projects

| Project | What it demonstrates | Run / preview |
| --- | --- | --- |
| [Price Audit](projects/price_audit/) | Exact-SKU supplier comparison, Decimal money, spreadsheet-safe export | Python CLI |
| [Booking API](projects/booking_api/) | SQLite transactions, overlapping-slot protection, JSON validation | Local HTTP API |
| [Quote Builder](projects/quote_builder/) | JSON → escaped, printable commercial proposal | [Sample proposal](demos/proposal.html) |
| [Site Watch](projects/site_watch/) | Bounded HTTP health checks, timeouts and HEAD fallback | Python CLI |
| [Sales Lens](projects/sales-dashboard/) | Local CSV parsing, filters, integer-cent totals and charts | [Interactive dashboard](https://madcornball.github.io/freelance-toolkit/projects/sales-dashboard/) |

## Quick start

Python **3.11+** for the four Python projects; **no third-party Python packages** required.
Node.js **20+** is only needed to run JavaScript tests. A modern browser runs the dashboard.
Commands below start from the repository root. On Windows, `py` can replace `python`.

```sh
python -m unittest discover -s tests -v
node --test tests/sales.test.mjs
python -m projects.price_audit --current samples/current.csv --supplier samples/supplier.csv --output report.json --csv changes.csv
python -m projects.quote_builder samples/quote.json --output proposal.html
python -m projects.booking_api --db bookings.sqlite3 --port 8002
```

For static previews, run `python -m http.server 8000 --bind 127.0.0.1` and open
`http://127.0.0.1:8000/`. ES modules require HTTP rather than opening the dashboard with `file://`.

## Scope and safety

- All sample customers, orders, prices and proposals are fictional. No private store code, credentials or customer data is included.
- Booking API is **local-only and unauthenticated**. It is not ready for public deployment; production use requires authentication, rate limiting, HTTPS, operational monitoring and business-specific rules.
- Price Audit does **not** update a database. Unknown SKUs need human review; it never guesses a match from a name.
- Quotes are commercial proposals, **not tax invoices**. No tax or legal compliance is implied.
- Site Watch checks only URLs supplied by the operator. Do not expose it as a public URL-fetch endpoint or use it to load-test third-party systems.
- Sales CSV is processed in the browser. There are no analytics, uploads or external scripts in these static demos.

## Verification

The Python suite uses temporary files/SQLite databases and mocked HTTP responses. It includes a concurrent booking collision test.
The Node suite checks CSV quoting, invalid dates, integer-cent arithmetic and filtering. No external network calls are made by either suite.
GitHub Actions runs both suites on pushes and pull requests.

## Author

[Vladyslav Hlushko / MadCornball](https://github.com/MadCornball) — Python / Django development, data tools and integrations.
