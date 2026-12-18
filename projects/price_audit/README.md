# Price Audit

A read-only CSV/Excel price-review application using **exact SKU** matches. Upload two lists, choose their SKU/price/name columns, review changes and export CSV/JSON. Unknown products and items missing from the supplier list remain separate review queues.

[Try the browser CSV preview](https://madcornball.github.io/freelance-toolkit/projects/price_audit/ui/)

## Full local application

```sh
python -m pip install -r requirements.txt
python -m projects.price_audit.web --port 8001
```

Open `http://127.0.0.1:8001/`. This mode accepts `.csv` and `.xlsx` (first sheet), including custom column names. Files stay in memory; there is no database connection. Limits: 2 MB per file, 10,000 data rows and 30 columns. XLSX expanded contents are bounded; formulas are rejected rather than evaluated.

Sample Excel files: [current.xlsx](../../samples/current.xlsx), [supplier.xlsx](../../samples/supplier.xlsx). Regenerate with `python samples/make_workbooks.py`. Choose **Article**, **Unit cost**, **Product title** in the mapping controls. Keep SKUs as text in Excel if leading zeroes matter; the application will not invent missing zeroes.

The report shows absolute/percentage price changes, unchanged counts, unknown SKUs and catalog entries missing from the supplier list. A zero previous price has no percentage value. Search and view filters affect CSV export; JSON exports the complete report. The table previews 200 rows without truncating the export.

## CLI

From the repository root:

```sh
python -m projects.price_audit --current samples/current.csv --supplier samples/supplier.csv --output report.json --csv changes.csv
```

CLI input requires `sku,price`; `name` is optional. `.xlsx` is accepted with those headers; use the web UI for arbitrary column mapping. UTF-8 BOM, comma/semicolon/tab delimiters and decimal commas are supported for CSV.
SKUs must be unique and nonempty; prices must be finite, nonnegative and have at most two decimal places.

The sample produces **2 changes, 1 unchanged SKU and 1 unknown SKU**. JSON contains old/new prices and unknown entries; the optional CSV contains only confirmed price changes. Formula-like CSV text is prefixed with an apostrophe.

Inputs are never overwritten by the CLI. Outputs can replace earlier reports, so use distinct report names when history matters. Products absent from the supplier file are left alone. There is no fuzzy matching, PDF extraction or database mutation.

## Preview vs server

GitHub Pages has no Python backend: its interactive preview handles CSV only, on the visitor's device. For Excel use the local app. The browser preview accepts comma/semicolon CSV; the Python app also accepts tabs. Demo data is fictional. No real supplier or store data is shipped.
