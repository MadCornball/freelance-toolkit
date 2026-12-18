# Quote Studio / Builder

Generate an HTML commercial proposal from JSON, then print or save it as PDF in a browser.

[Open the proposal editor](https://madcornball.github.io/freelance-toolkit/projects/quote_builder/ui/)

## Browser editor

- Add/remove up to 100 deliverables; fractional quantities support three decimals.
- Edit business/client names, reference, validity date and scope/terms.
- Choose Forest, Navy or Plum styling and review the live document preview.
- Export standalone HTML or portable JSON; use **Print / Save PDF** for browser PDF output.
- Save/load/delete one draft on your device. Nothing is saved automatically or sent to a server.
- Import a JSON proposal (maximum 100 KB). Invalid imports do not replace the current editor.

Run `python -m http.server 8000 --bind 127.0.0.1` from the repository root and open
`http://127.0.0.1:8000/projects/quote_builder/ui/`, or use the public preview.
Modern browsers need BigInt and ES modules. Drafts belong to that browser/site;
clearing site data removes them. Use fictional data on the public demo.

## Python CLI

```sh
python -m projects.quote_builder samples/quote.json --output proposal.html
```

Input: `title`, `sender`, `client`, `currency` (`UAH`, `USD` or `EUR`) and `items` containing `description`, `quantity`, `unit_price`. Optional: `reference`, `valid_until` (`YYYY-MM-DD`), `notes`, `theme` (`forest`, `navy`, `plum`). JSON exported by the editor can be used by this CLI.
The supplied fictional proposal totals **525.00 USD**.

All text is HTML-escaped. Positive finite quantities/rates are validated. Rates and line amounts use decimal HALF_UP rounding to two places; the total is the sum of rounded lines.
1–100 items are supported. There are no external fonts or scripts.

The browser uses BigInt-scaled arithmetic and Python uses Decimal. Quantities
support up to three decimal places; rates accept up to three and are rounded to
two before calculating each line. A rate rounded to zero is rejected. For
example, `1.5 × 1.005` becomes `1.5 × 1.01 = 1.52`. There are no taxes, discounts,
exchange-rate conversions, signature collection or payment processing.

This is a **commercial proposal, not a tax invoice**. It does not calculate taxes or claim compliance with any invoicing system. The output file may replace an earlier proposal; the input cannot be the output path.
