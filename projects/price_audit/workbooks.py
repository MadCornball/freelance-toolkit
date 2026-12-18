"""Bounded CSV/XLSX ingestion. Files are read in memory, never persisted by the UI."""
import csv
import io
import zipfile
from xml.etree.ElementTree import ParseError
from decimal import Decimal, InvalidOperation
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 10000


def read_table(filename, content):
    if len(content) > MAX_BYTES:
        raise ValueError('Maximum file size: 2 MB')
    extension = Path(filename).suffix.lower()
    if extension == '.csv':
        text = content.decode('utf-8-sig')
        try:
            dialect = csv.Sniffer().sniff(text[:4096], delimiters=',;\t')
        except csv.Error as error:
            raise ValueError('Cannot detect CSV delimiter') from error
        rows = list(csv.reader(io.StringIO(text), dialect))
    elif extension == '.xlsx':
        import defusedxml  # Required, not optional: XML entity protections.
        from defusedxml.common import DefusedXmlException
        from openpyxl import load_workbook
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                if len(archive.infolist()) > 200 or sum(i.file_size for i in archive.infolist()) > 20 * 1024 * 1024:
                    raise ValueError('Workbook expands beyond safe limits')
            workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=False, keep_links=False)
            try:
                sheet = workbook.worksheets[0]
                if sheet.max_column and sheet.max_column > 30:
                    raise ValueError('Maximum: 30 columns')
                rows = []
                for index, cells in enumerate(sheet.iter_rows()):
                    if index > MAX_ROWS:
                        raise ValueError('Maximum: 10,000 data rows')
                    row = []
                    for cell in cells:
                        if cell.data_type == 'f':
                            raise ValueError('Formulas are not accepted; export values instead')
                        row.append('' if cell.value is None else str(cell.value))
                    rows.append(row)
            finally:
                workbook.close()
        except (zipfile.BadZipFile, KeyError, IndexError, ParseError, DefusedXmlException, OSError) as error:
            raise ValueError('Invalid XLSX workbook') from error
    else:
        raise ValueError('Supported file types: .csv and .xlsx (not .xls)')
    rows = [row for row in rows if any(str(value).strip() for value in row)]
    if len(rows) < 2 or len(rows) > MAX_ROWS + 1:
        raise ValueError('Provide a header and 1–10,000 data rows')
    header = [str(value).strip() for value in rows[0]]
    if len(header) > 30 or any(not key for key in header) or len(set(header)) != len(header):
        raise ValueError('Use 1–30 unique, nonempty column headers')
    if any(len(row) != len(header) for row in rows[1:]):
        raise ValueError('Each row must have the same number of columns as the header')
    return header, rows[1:]


def normalize(header, rows, mapping):
    if not isinstance(mapping, dict):
        raise ValueError('Column mapping must be an object')
    sku_col, price_col, name_col = (mapping.get(key) for key in ('sku', 'price', 'name'))
    selected = [sku_col, price_col] + ([name_col] if name_col else [])
    if any(key not in header for key in selected) or len(set(selected)) != len(selected):
        raise ValueError('Choose distinct SKU, price and optional name columns')
    result = {}
    for index, row in enumerate(rows, 2):
        values = dict(zip(header, row))
        sku = values[sku_col].strip()
        if not sku or sku in result:
            raise ValueError(f'Row {index}: empty or duplicate SKU')
        try:
            price = Decimal(values[price_col].replace(',', '.').strip())
            if not price.is_finite() or not 0 <= price <= Decimal('999999999') or price != price.quantize(Decimal('.01')):
                raise ValueError('Invalid money')
        except (InvalidOperation, ValueError) as error:
            raise ValueError(f'Row {index}: invalid price for {sku}') from error
        result[sku] = dict(sku=sku, name=values.get(name_col, ''), price=f'{price:.2f}')
    return result


def audit(current, supplier):
    from .__main__ import compare
    report = compare(current, supplier)
    for item in report['changes']:
        old, new = Decimal(item['old_price']), Decimal(item['new_price'])
        item['delta'] = f'{new - old:.2f}'
        item['percent'] = f'{(new-old)/old*100:.2f}' if old else None
    report['missing_from_supplier'] = [current[sku] for sku in sorted(current.keys() - supplier.keys())]
    report['summary']['missing'] = len(report['missing_from_supplier'])
    return report
