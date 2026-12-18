import argparse
import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from html import escape
from pathlib import Path


def number(value, maximum):
    try:
        result = Decimal(str(value))
        if not result.is_finite() or result <= 0 or result > maximum:
            raise ValueError('Value is out of range')
        return result
    except (InvalidOperation, ValueError) as error:
        raise ValueError('Expected a positive finite number') from error


def build_quote(data):
    if not isinstance(data, dict):
        raise ValueError('Expected a JSON object')
    if data.get('currency', 'UAH') not in ('UAH', 'USD', 'EUR'):
        raise ValueError('Supported currencies: UAH, USD, EUR')
    items = data.get('items', [])
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        raise ValueError('Provide 1 to 100 line items')
    rows, total = [], Decimal('0')
    for item in items:
        quantity = number(item['quantity'], Decimal('100000'))
        price = number(item['unit_price'], Decimal('10000000')).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
        amount = (quantity * price).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
        total += amount
        rows.append('<tr><td>' + escape(str(item['description'])) + f'</td><td>{quantity}</td><td>{price:.2f}</td><td>{amount:.2f}</td></tr>')
    currency = data.get('currency', 'UAH')
    title, sender, client = [escape(str(data.get(key, default))) for key, default in (
        ('title', 'Commercial proposal'), ('sender', 'Demo Studio'), ('client', 'Example Client'))]
    html = f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>body{{margin:0;background:#edf1f4;color:#172b35;font:16px/1.6 system-ui,sans-serif}}main{{max-width:850px;margin:50px auto;padding:48px;background:white;border-radius:16px}}h1{{font-size:36px;line-height:1.2}}.label{{color:#346859;text-transform:uppercase;letter-spacing:.12em;font-size:12px}}table{{width:100%;border-collapse:collapse;margin:35px 0}}td,th{{padding:12px;border-bottom:1px solid #dce4e6;text-align:right}}td:first-child,th:first-child{{text-align:left}}.total{{font-size:26px;text-align:right}}footer{{color:#667984;font-size:12px}}@media(max-width:600px){{main{{margin:0;padding:24px;border-radius:0}}td,th{{padding:8px 4px;font-size:12px}}}}@media print{{body{{background:white}}main{{margin:0;max-width:none;padding:0}}}}</style>
<main><p class="label">{sender}</p><h1>{title}</h1><p>Prepared for: <strong>{client}</strong></p><table><thead><tr><th>Deliverable</th><th>Qty</th><th>Rate</th><th>Amount</th></tr></thead><tbody>{''.join(rows)}</tbody></table><p class="total">Total: <strong>{total:.2f} {currency}</strong></p><footer>Commercial proposal — not a tax invoice. Sample data is fictional. Print or save as PDF using your browser.</footer></main></html>'''
    return html, total


def main():
    parser = argparse.ArgumentParser(description='Generate a printable HTML proposal from JSON.')
    parser.add_argument('input', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error('Output must not overwrite the input')
    try:
        html, total = build_quote(json.loads(args.input.read_text(encoding='utf-8')))
    except (KeyError, TypeError, ValueError, OSError) as error:
        parser.error(str(error))
    args.output.write_text(html, encoding='utf-8')
    print(f'Total: {total:.2f}')


if __name__ == '__main__':
    main()
