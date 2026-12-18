"""Regenerate fictional XLSX samples from the tracked CSV fixtures."""
import csv
from pathlib import Path
from openpyxl import Workbook

root = Path(__file__).parent
for name in ('current', 'supplier'):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Prices'
    with (root / f'{name}.csv').open(encoding='utf-8-sig', newline='') as source:
        reader = csv.DictReader(source)
        sheet.append(['Article', 'Product title', 'Unit cost'])
        for row in reader:
            sheet.append([row['sku'], row.get('name', ''), float(row['price'])])
    sheet.column_dimensions['A'].width = 20
    sheet.column_dimensions['B'].width = 32
    sheet.column_dimensions['C'].width = 18
    workbook.save(root / f'{name}.xlsx')
    workbook.close()
