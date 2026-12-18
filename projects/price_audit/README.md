# Price Audit

A read-only comparison of current and supplier CSV prices using **exact SKU** matches.
Useful as a review step before importing a supplier price list.

From the repository root:

```sh
python -m projects.price_audit --current samples/current.csv --supplier samples/supplier.csv --output report.json --csv changes.csv
```

Input requires `sku,price`; `name` is optional. UTF-8 BOM, comma/semicolon/tab delimiters and decimal commas are supported.
SKUs must be unique and nonempty; prices must be finite, nonnegative and have at most two decimal places.

The sample produces **2 changes, 1 unchanged SKU and 1 unknown SKU**. JSON contains old/new prices and unknown entries; the optional CSV contains only confirmed price changes. Formula-like CSV text is prefixed with an apostrophe.

Inputs are never overwritten by the CLI. Outputs can replace earlier reports, so use distinct report names when history matters. Products absent from the supplier file are left alone. There is no fuzzy matching, PDF extraction or database mutation.
