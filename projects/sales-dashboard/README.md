# Sales Lens

A dependency-free, local-first sales dashboard. Import CSV, filter by date/category, inspect category revenue and export summary JSON.

[Live demo](https://madcornball.github.io/freelance-toolkit/projects/sales-dashboard/)

```sh
python -m http.server 8000 --bind 127.0.0.1
```

Open `http://127.0.0.1:8000/projects/sales-dashboard/`.

CSV columns:

```csv
order_id,date,category,product,quantity,unit_price
S-1,2026-12-01,Packaging,Paper cups,10,52.50
```

- UTF-8 CSV; quoted commas, escaped quotes and embedded newlines supported.
- ISO dates, positive integer quantities and nonnegative prices with up to two decimals.
- Currency is UAH. Money is aggregated as integer cents, not floating-point currency.
- Limits: 2 MB, 10,000 rows; table preview shows the first 100 filtered rows.
- A repeated order ID counts once in the filtered order total.
- User-provided labels are rendered with `textContent`, never interpreted as HTML.
- Invalid uploads leave the previous dataset intact and show an error.

No server, tracking, upload or account is involved. Refreshing restores the fictional sample, not the uploaded file. Summary export contains totals/category groups, not detailed sales rows.
