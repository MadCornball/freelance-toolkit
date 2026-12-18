import argparse
import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from html import escape
from pathlib import Path
from datetime import date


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
    metadata = {}
    for key, default, limit in [('title','Commercial proposal',120),('sender','Demo Studio',120),('client','Example Client',120),('reference','',60),('valid_until','',10),('notes','',2000)]:
        value = data.get(key, default)
        if not isinstance(value, str) or len(value) > limit or (key in ('title','sender','client') and not value.strip()):
            raise ValueError(f'{key}: invalid text or length')
        metadata[key] = escape(value.strip())
    if data.get('valid_until'):
        if date.fromisoformat(data['valid_until']).isoformat()!=data['valid_until']:
            raise ValueError('Use an ISO expiry date: YYYY-MM-DD')
    theme = data.get('theme','forest')
    if theme not in ('forest','navy','plum'):
        raise ValueError('Supported themes: forest, navy, plum')
    accent = {'forest':'#205e4e','navy':'#214d70','plum':'#633b65'}[theme]
    items = data.get('items', [])
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        raise ValueError('Provide 1 to 100 line items')
    rows, total = [], Decimal('0')
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get('description'),str) or not item['description'].strip() or len(item['description']) > 300:
            raise ValueError('Enter a line description with 1–300 characters')
        quantity = number(item.get('quantity'), Decimal('100000'))
        if quantity != quantity.quantize(Decimal('.001')):
            raise ValueError('Quantity supports up to three decimal places')
        raw_price = number(item.get('unit_price'), Decimal('10000000'))
        if raw_price != raw_price.quantize(Decimal('.001')):
            raise ValueError('Rate supports up to three decimal places')
        price = raw_price.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
        if not price:
            raise ValueError('Rate rounds to zero')
        amount = (quantity * price).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
        total += amount
        rows.append('<tr><td>' + escape(str(item['description'])) + f'</td><td>{quantity}</td><td>{price:.2f}</td><td>{amount:.2f}</td></tr>')
    currency = data.get('currency', 'UAH')
    title, sender, client = [metadata[key] for key in ('title','sender','client')]
    reference = ('Reference: '+metadata['reference']) if metadata['reference'] else ''
    valid_until = (' · Valid until: '+metadata['valid_until']) if metadata['valid_until'] else ''
    notes = '<h2>Scope & terms</h2><p style="white-space:pre-wrap">'+metadata['notes']+'</p>' if metadata['notes'] else ''
    html = f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>body{{margin:0;background:#edf1f4;color:#172b35;font:16px/1.6 system-ui,sans-serif}}main{{max-width:850px;margin:50px auto;padding:48px;background:white;border-radius:16px}}h1{{font-size:36px;line-height:1.2}}.label{{color:#346859;text-transform:uppercase;letter-spacing:.12em;font-size:12px}}table{{width:100%;border-collapse:collapse;margin:35px 0}}td,th{{padding:12px;border-bottom:1px solid #dce4e6;text-align:right}}td:first-child,th:first-child{{text-align:left}}.total{{font-size:26px;text-align:right}}footer{{color:#667984;font-size:12px}}@media(max-width:600px){{main{{margin:0;padding:24px;border-radius:0}}td,th{{padding:8px 4px;font-size:12px}}}}@media print{{body{{background:white}}main{{margin:0;max-width:none;padding:0}}}}</style>
<main style="border-top:8px solid {accent}"><p class="label">{sender}</p><h1>{title}</h1><p>Prepared for: <strong>{client}</strong></p><p>{reference}{valid_until}</p><table><thead><tr><th>Deliverable</th><th>Qty</th><th>Rate</th><th>Amount</th></tr></thead><tbody>{''.join(rows)}</tbody></table><p class="total">Total: <strong>{total:.2f} {currency}</strong></p>{notes}<footer>Commercial proposal — not a tax invoice. No tax calculation or payment collection. Print or save as PDF using your browser.</footer></main></html>'''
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
