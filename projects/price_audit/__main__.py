import argparse
import csv
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path


def read_prices(path):
    if Path(path).suffix.lower() == '.xlsx':
        from .workbooks import normalize, read_table
        header, rows = read_table(Path(path).name, Path(path).read_bytes())
        return normalize(header, rows, {'sku': 'sku', 'price': 'price', 'name': 'name' if 'name' in header else ''})
    with Path(path).open(encoding='utf-8-sig', newline='') as source:
        sample = source.read(4096)
        source.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=',;\t')
        except csv.Error as error:
            raise ValueError('Expected a CSV with sku and price columns') from error
        reader = csv.DictReader(source, dialect=dialect)
        if not {'sku', 'price'} <= set(reader.fieldnames or []):
            raise ValueError('Required columns: sku, price')
        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError('Duplicate column names are not allowed')
        result = {}
        for number, row in enumerate(reader, 2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f'Line {number}: incorrect column count')
            sku = (row.get('sku') or '').strip()
            if not sku or sku in result:
                raise ValueError(f'Line {number}: empty or duplicate SKU')
            try:
                price = Decimal((row.get('price') or '').replace(',', '.').strip())
                if not price.is_finite() or price < 0 or price > Decimal('999999999') or price != price.quantize(Decimal('.01')):
                    raise ValueError('Invalid money value')
            except (InvalidOperation, ValueError) as error:
                raise ValueError(f'Line {number}: invalid price for {sku}') from error
            result[sku] = {'sku': sku, 'name': row.get('name', ''), 'price': f'{price:.2f}'}
        return result


def compare(current, supplier):
    changes, unchanged, unknown = [], [], []
    for sku, item in sorted(supplier.items()):
        if sku not in current:
            unknown.append(item)
        elif Decimal(item['price']) == Decimal(current[sku]['price']):
            unchanged.append(sku)
        else:
            changes.append({'sku': sku, 'name': current[sku]['name'],
                            'old_price': current[sku]['price'], 'new_price': item['price']})
    return {'changes': changes, 'unchanged': unchanged, 'unknown_skus': unknown,
            'summary': {'changed': len(changes), 'unchanged': len(unchanged), 'unknown': len(unknown)}}


def spreadsheet_safe(value):
    value = str(value)
    return "'" + value if value.lstrip().startswith(('=', '+', '-', '@')) else value


def export_changes(path, rows):
    with Path(path).open('w', encoding='utf-8-sig', newline='') as target:
        writer = csv.DictWriter(target, fieldnames=['sku', 'name', 'old_price', 'new_price'])
        writer.writeheader()
        writer.writerows({key: spreadsheet_safe(value) for key, value in row.items()} for row in rows)


def main():
    parser = argparse.ArgumentParser(description='Read-only supplier price audit by exact SKU.')
    parser.add_argument('--current', type=Path, required=True)
    parser.add_argument('--supplier', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--csv', type=Path)
    args = parser.parse_args()
    if args.output.resolve() in (args.current.resolve(), args.supplier.resolve()):
        parser.error('Output must not overwrite an input file')
    if args.csv and args.csv.resolve() in (args.current.resolve(), args.supplier.resolve(), args.output.resolve()):
        parser.error('CSV output must be a separate file')
    try:
        report = compare(read_prices(args.current), read_prices(args.supplier))
    except (ValueError, OSError) as error:
        parser.error(str(error))
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if args.csv:
        export_changes(args.csv, report['changes'])
    print(json.dumps(report['summary']))


if __name__ == '__main__':
    main()
