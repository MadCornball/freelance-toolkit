import base64
import io
import json
import sqlite3
import tempfile
import unittest
import zipfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import Workbook
from projects.price_audit.workbooks import read_table, normalize, audit
from projects.price_audit.web import application as price_app
from projects.booking_api.__main__ import BookingStore, ConflictError, application


def request(app, path, method='GET', data=None, **extra):
    path, _, query = path.partition('?')
    body = json.dumps(data).encode() if data is not None else b''
    environ = dict(PATH_INFO=path, QUERY_STRING=query, REQUEST_METHOD=method,
        CONTENT_LENGTH=str(len(body)), CONTENT_TYPE='application/json', HTTP_HOST='127.0.0.1:8002', **{'wsgi.input': io.BytesIO(body)})
    environ.update(extra)
    status, headers = [], []
    content = b''.join(app(environ, lambda s, h: (status.append(s), headers.extend(h))))
    return status[0], content, dict(headers)


class WorkbookTests(unittest.TestCase):
    def xlsx(self, rows):
        workbook = Workbook()
        for row in rows: workbook.active.append(row)
        target = io.BytesIO()
        workbook.save(target)
        workbook.close()
        return target.getvalue()

    def test_xlsx_mapping_and_comparison(self):
        header, rows = read_table('list.xlsx', self.xlsx([['Article', 'Title', 'Cost'], ['A', 'Cup', 12.5]]))
        current = normalize(header, rows, {'sku': 'Article', 'name': 'Title', 'price': 'Cost'})
        supplier = normalize(*read_table('list.csv', b'sku,name,price\nA,Cup,15\nB,Box,5'), {'sku': 'sku', 'price': 'price', 'name': 'name'})
        result = audit(current, supplier)
        self.assertEqual(result['changes'][0]['delta'], '2.50')
        self.assertEqual(result['changes'][0]['percent'], '20.00')
        self.assertEqual(result['summary']['unknown'], 1)

    def test_numeric_skus_do_not_guess_leading_zeroes(self):
        current = normalize(*read_table('data.xlsx', self.xlsx([['sku', 'price'], [123, 5]])), {'sku': 'sku', 'price': 'price'})
        self.assertIn('123', current)
        self.assertNotIn('00123', current)

    def test_formula_rejected(self):
        with self.assertRaises(ValueError):
            read_table('data.xlsx', self.xlsx([['sku', 'price'], ['A', '=1+1']]))

    def test_invalid_workbooks_and_limits(self):
        for name, content in [('a.xls', b'abc'), ('a.xlsx', b'not zip'), ('a.csv', b'a' * (2*1024*1024+1)), ('a.csv', b'sku,price\nA,1,extra')]:
            with self.subTest(name=name), self.assertRaises(ValueError): read_table(name, content)

    def test_zip_bomb_budget(self):
        target = io.BytesIO()
        with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('oversized.xml', 'x' * (21*1024*1024))
        with self.assertRaisesRegex(ValueError, 'safe limits'): read_table('a.xlsx', target.getvalue())

    def test_duplicate_headers_and_skus(self):
        with self.assertRaises(ValueError): read_table('a.csv', b'sku,price,price\nA,1,2')
        with self.assertRaises(ValueError): normalize(*read_table('a.csv', b'sku,price\nA,1\nA,2'), {'sku': 'sku', 'price': 'price'})

    def test_zero_baseline_and_missing(self):
        current = {'A': {'sku':'A','name':'A','price':'0.00'}, 'B': {'sku':'B','name':'B','price':'1.00'}}
        supplier = {'A': {'sku':'A','name':'A','price':'2.00'}}
        result = audit(current, supplier)
        self.assertIsNone(result['changes'][0]['percent'])
        self.assertEqual(result['summary']['missing'], 1)

    def test_mapping_must_be_distinct(self):
        with self.assertRaises(ValueError): normalize(['sku','price'], [['A','1']], {'sku':'sku','price':'sku'})

    def file(self, value=b'sku,name,price\nA,Cup,1'):
        return {'name':'input.csv','content':base64.b64encode(value).decode()}

    def test_price_ui_routes_and_inspection(self):
        status, content, headers = request(price_app, '/')
        self.assertEqual(status, '200 OK')
        self.assertIn(b'data-mode="server"', content)
        self.assertIn("frame-ancestors 'none'", headers['Content-Security-Policy'])
        for path in ('/app.js','/data.js','/business-ui.css','/sales-dashboard/data.js'):
            self.assertEqual(request(price_app, path)[0], '200 OK')
        status, content, _ = request(price_app, '/api/inspect', 'POST', self.file())
        self.assertEqual(json.loads(content)['count'], 1)

    def test_compare_api(self):
        mapping = {'sku':'sku','price':'price','name':'name'}
        payload = dict(current=self.file(), supplier=self.file(b'sku,name,price\nA,Cup,2'), current_mapping=mapping, supplier_mapping=mapping)
        status, content, _ = request(price_app, '/api/compare', 'POST', payload)
        self.assertEqual(status, '200 OK')
        self.assertEqual(json.loads(content)['changes'][0]['new_price'], '2.00')

    def test_cross_origin_bad_base64_and_body_rejected(self):
        self.assertEqual(request(price_app, '/api/inspect', 'POST', self.file(), HTTP_ORIGIN='https://evil.example')[0], '403 Forbidden')
        self.assertEqual(request(price_app, '/api/inspect', 'POST', {'name':'a.csv','content':'!bad!'})[0], '400 Bad Request')
        self.assertEqual(request(price_app, '/api/inspect', 'POST', [])[0], '400 Bad Request')


class BookingWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'booking.sqlite3'
        self.now = lambda: datetime(2030,1,7,8,tzinfo=timezone.utc)
        self.store = BookingStore(self.path, now=self.now)
        self.key = 'test-only-administrator-key-not-for-production'
        self.app = application(self.store, self.key)

    def payload(self, start='2030-01-07T10:00:00Z'):
        return dict(service='consultation', customer='Example', starts_at=start)

    def test_availability_excludes_booked_and_cancel_restores(self):
        before = self.store.available('consultation','2030-01-07')
        booking = self.store.book(self.payload())
        self.assertNotIn(booking['starts_at'], self.store.available('consultation','2030-01-07'))
        self.store.cancel(booking['id'], booking['management_token'])
        self.assertEqual(before, self.store.available('consultation','2030-01-07'))

    def test_customer_token_is_hashed_and_not_listed(self):
        booking = self.store.book(self.payload())
        with self.store.connect() as db:
            saved = dict(db.execute('SELECT * FROM bookings').fetchone())
        self.assertNotEqual(saved['management_hash'], booking['management_token'])
        self.assertNotIn('management_hash', self.store.list_bookings()[0])
        self.assertNotIn('management_token', self.store.list_bookings()[0])
        with self.assertRaises(PermissionError): self.store.cancel(booking['id'], 'wrong-token')

    def test_reschedule_conflict_rolls_back(self):
        first = self.store.book(self.payload())
        self.store.book(self.payload('2030-01-07T11:00:00Z'))
        with self.assertRaises(ConflictError): self.store.reschedule(first['id'], '2030-01-07T11:00:00Z')
        self.assertEqual(next(r for r in self.store.list_bookings() if r['id']==first['id'])['starts_at'], first['starts_at'])
        moved = self.store.reschedule(first['id'],'2030-01-07T12:00:00Z')
        self.assertEqual(moved['starts_at'], '2030-01-07T12:00:00+00:00')

    def test_schedule_policy(self):
        for start in ('2030-01-06T10:00:00Z','2030-01-07T08:00:00Z','2030-01-07T10:15:00Z','2030-01-07T17:00:00Z'):
            with self.subTest(start=start), self.assertRaises(ValueError): self.store.book(self.payload(start))
        self.assertEqual(self.store.available('consultation','2030-01-12'), [])
        with self.assertRaises(ValueError): self.store.available('consultation','2031-01-01')

    def test_persistent_bookings(self):
        self.store.book(self.payload())
        self.assertEqual(len(BookingStore(self.path, now=self.now).list_bookings()), 1)

    def test_old_database_upgrades_without_data_loss(self):
        path = Path(self.temp.name) / 'legacy.sqlite3'
        with closing(sqlite3.connect(path)) as db:
            db.execute('CREATE TABLE bookings (id TEXT PRIMARY KEY,service TEXT,customer TEXT,starts_at TEXT,ends_at TEXT)')
            db.execute("INSERT INTO bookings VALUES ('old','consultation','Example','2030-01-07T09:00:00+00:00','2030-01-07T09:30:00+00:00')")
            db.commit()
        upgraded = BookingStore(path, now=self.now)
        self.assertEqual(upgraded.list_bookings()[0]['status'], 'active')
        upgraded.cancel('old', admin=True)

    def test_admin_routes_require_key(self):
        for path in ('/api/admin/bookings','/api/admin/bookings/x/cancel'):
            self.assertEqual(request(self.app,path)[0], '401 Unauthorized')
        self.assertEqual(request(self.app,'/api/admin/bookings',HTTP_AUTHORIZATION='Bearer '+self.key)[0], '200 OK')

    def test_public_create_cancel_and_privacy(self):
        status, body, _ = request(self.app,'/api/bookings','POST',self.payload())
        self.assertEqual(status,'201 Created')
        booking = json.loads(body)
        self.assertEqual(request(self.app,'/api/bookings')[0], '404 Not Found')
        status, body, _ = request(self.app,'/api/availability?date=2030-01-07&service=consultation')
        self.assertNotIn('Example',body.decode())
        self.assertEqual(request(self.app,f"/api/bookings/{booking['id']}/cancel",'POST',{'management_token':booking['management_token']})[0], '200 OK')

    def test_admin_move_cancel_and_cross_origin(self):
        booking = self.store.book(self.payload())
        headers = {'HTTP_AUTHORIZATION':'Bearer '+self.key}
        self.assertEqual(request(self.app,f"/api/admin/bookings/{booking['id']}/reschedule",'POST',{'starts_at':'2030-01-07T12:00:00Z'},**headers)[0], '200 OK')
        self.assertEqual(request(self.app,f"/api/admin/bookings/{booking['id']}/cancel",'POST',{},**headers)[0], '200 OK')
        self.assertEqual(request(self.app,'/api/bookings','POST',self.payload(),HTTP_ORIGIN='https://evil.example')[0], '403 Forbidden')
