# Sales Lens

A dependency-free, local-first sales dashboard. Import CSV, filter by date/category, inspect category revenue and export summary JSON.

## Analytics workspace

- Daily revenue chart with zero-revenue days included.
- Equal-length previous-period comparison, average order value and revenue change.
- Leading product/category combinations and category revenue share.
- Search by product/order ID; category and date filters apply to both comparison periods.
- Stable table sorting, 20/50/100 rows per page, full filtered CSV and JSON summary exports.
- Print report / Save PDF through the browser.

Reporting periods are 1–366 days. An omitted range uses the dataset's minimum
and maximum dates. If the CSV spans more than 366 days, split it into a reporting
extract before uploading. The previous period immediately precedes the selected
one and uses the same number of days. Missing days count as zero—not proof that
no business occurred. Upload both periods for a meaningful comparison; a zero
baseline is shown as **No baseline**, never an invented percentage increase.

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
- Limits: 2 MB, 10,000 rows; paginated table uses 20/50/100 rows per page. Pagination does not truncate exports or metrics.
- A repeated order ID counts once in the filtered order total.
- User-provided labels are rendered with `textContent`, never interpreted as HTML.
- Invalid uploads leave the previous dataset intact and show an error.

No server, tracking, upload or account is involved. Refreshing restores the fictional sample, not the uploaded file. JSON summary includes period comparison, daily/category/product aggregates and active filters, not detailed sales rows. CSV exports all filtered records in the chosen sort order with formula-like text escaped. Currency is fixed to UAH; there is no conversion, tax accounting, returns or refund model.
