# Quote Builder

Generate an HTML commercial proposal from JSON, then print or save it as PDF in a browser.

```sh
python -m projects.quote_builder samples/quote.json --output proposal.html
```

Input: `title`, `sender`, `client`, `currency` (`UAH`, `USD` or `EUR`) and `items` containing `description`, `quantity`, `unit_price`.
The supplied fictional proposal totals **525.00 USD**.

All text is HTML-escaped. Positive finite quantities/rates are validated. Rates and line amounts use decimal HALF_UP rounding to two places; the total is the sum of rounded lines.
1–100 items are supported. There are no external fonts or scripts.

This is a **commercial proposal, not a tax invoice**. It does not calculate taxes or claim compliance with any invoicing system. The output file may replace an earlier proposal; the input cannot be the output path.
