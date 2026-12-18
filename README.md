# Freelance Toolkit

Five runnable business-software projects by **Vladyslav Hlushko / MadCornball**.
Built to demonstrate data validation, backend transactions, precise money calculations and usable interfaces—not to represent paid client work.

[Portfolio & demos](https://madcornball.github.io/freelance-toolkit/) · [GitHub profile](https://github.com/MadCornball)

## Projects

| Project | What it demonstrates | Run / preview |
| --- | --- | --- |
| [Price Audit](projects/price_audit/) | CSV/XLSX upload, column mapping, difference review, safe reports | [Browser CSV preview](https://madcornball.github.io/freelance-toolkit/projects/price_audit/ui/) + local Python app |
| [Booking Desk / API](projects/booking_api/) | Calendar, free slots, protected manager, cancellation & rescheduling | [Browser preview](https://madcornball.github.io/freelance-toolkit/projects/booking_api/ui/) + local SQLite app |
| [Quote Builder](projects/quote_builder/) | JSON → escaped, printable commercial proposal | [Sample proposal](demos/proposal.html) |
| [Site Watch](projects/site_watch/) | Bounded HTTP health checks, timeouts and HEAD fallback | Python CLI |
| [Sales Lens](projects/sales-dashboard/) | Local CSV parsing, filters, integer-cent totals and charts | [Interactive dashboard](https://madcornball.github.io/freelance-toolkit/projects/sales-dashboard/) |

## Quick start

Python **3.11+** for the four Python projects. Install the pinned dependencies for XLSX support and XML protections.
Node.js **20+** is only needed to run JavaScript tests. A modern browser runs the dashboard.
Commands below start from the repository root. On Windows, `py` can replace `python`.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
python -m projects.price_audit --current samples/current.csv --supplier samples/supplier.csv --output report.json --csv changes.csv
python -m projects.quote_builder samples/quote.json --output proposal.html
python -m projects.price_audit.web --port 8001
python -m projects.booking_api --db bookings.sqlite3 --port 8002
```

Run the two app-server commands in separate terminals. Open `http://127.0.0.1:8001/`
for CSV/Excel comparison and `http://127.0.0.1:8002/` for scheduling. The booking
server prints a private administrator key at startup; enter it only in your local manager workspace.

### Two explicit modes

| | GitHub Pages preview | Local Python application |
| --- | --- | --- |
| Price Audit | CSV parsing and review in browser | CSV/XLSX, server validation, in-memory uploads |
| Booking | Fictional localStorage appointments | SQLite persistence, protected admin routes, hashed cancellation tokens |

The preview is not a hosted production backend. No additional paid hosting is required to explore it.

For static previews, run `python -m http.server 8000 --bind 127.0.0.1` and open
`http://127.0.0.1:8000/`. ES modules require HTTP rather than opening the dashboard with `file://`.

## Scope and safety

- All sample customers, orders, prices and proposals are fictional. No private store code, credentials or customer data is included.
- Booking server is **local-only**, with bearer-key-protected management. It is not ready for public deployment; production use needs HTTPS, rate limiting, operational monitoring and staff-specific roles. See [security boundaries](SECURITY.md).
- Price Audit does **not** update a database. Unknown SKUs need human review; it never guesses a match from a name.
- Quotes are commercial proposals, **not tax invoices**. No tax or legal compliance is implied.
- Site Watch checks only URLs supplied by the operator. Do not expose it as a public URL-fetch endpoint or use it to load-test third-party systems.
- Sales CSV is processed in the browser. There are no analytics, uploads or external scripts in these static demos.

## Verification

The Python suite uses temporary files/SQLite databases and mocked HTTP responses. It includes real XLSX generation, upload/mapping checks, formula/ZIP limits, a concurrent booking collision test, authorization, migration, rescheduling rollback and cancellation flows.
The Node suite checks CSV quoting, invalid dates, integer-cent arithmetic, filtering and the interactive preview models. No external network calls are made by either suite.
GitHub Actions runs both suites on pushes and pull requests.

## Author

[Vladyslav Hlushko / MadCornball](https://github.com/MadCornball) — Python / Django development, data tools and integrations.
