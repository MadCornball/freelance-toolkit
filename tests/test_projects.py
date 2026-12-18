"""Deterministic tests: temporary databases/files, no external network calls."""
import io
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

from projects.price_audit.__main__ import read_prices, compare, export_changes
from projects.quote_builder.__main__ import build_quote
from projects.booking_api.__main__ import BookingStore, ConflictError, application
from projects.site_watch.__main__ import check_url, check_many

ROOT = Path(__file__).resolve().parents[1]


class PriceTests(unittest.TestCase):
    def read(self, text):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'prices.csv'
            path.write_text(text, encoding='utf-8-sig')
            return read_prices(path)

    def test_sample_report(self):
        current = read_prices(ROOT / 'samples/current.csv')
        supplier = read_prices(ROOT / 'samples/supplier.csv')
        self.assertEqual(compare(current, supplier)['summary'], {'changed': 2, 'unchanged': 1, 'unknown': 1})
        self.assertEqual(current['CUP-250']['price'], '52.50')

    def test_decimal_comma_and_semicolon(self):
        self.assertEqual(self.read('sku;price\nA;12,50\n')['A']['price'], '12.50')

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError): self.read('sku,price\nA,1\nA,2\n')

    def test_invalid_money(self):
        for price in ('NaN', 'Infinity', '-1', '1.234', '1000000000'):
            with self.subTest(price=price), self.assertRaises(ValueError):
                self.read(f'sku,price\nA,{price}\n')

    def test_missing_header(self):
        with self.assertRaises(ValueError): self.read('name,cost\nA,1\n')

    def test_malformed_columns(self):
        for text in ('sku,price,price\nA,1,2\n', 'sku,price\nA,1,extra\n', 'sku,price,name\nA,1\n'):
            with self.subTest(text=text), self.assertRaises(ValueError): self.read(text)

    def test_no_fuzzy_matching(self):
        current = self.read('sku,name,price\nA,Cup,1\n')
        supplier = self.read('sku,name,price\nB,Cup,2\n')
        self.assertEqual(compare(current, supplier)['summary']['unknown'], 1)

    def test_formula_in_export_is_escaped(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'out.csv'
            export_changes(path, [dict(sku='A', name='=1+1', old_price='1.00', new_price='2.00')])
            self.assertIn("'=1+1", path.read_text(encoding='utf-8-sig'))


class QuoteTests(unittest.TestCase):
    def test_sample_total(self):
        html, total = build_quote(json.loads((ROOT / 'samples/quote.json').read_text()))
        self.assertEqual(total, Decimal('525.00'))
        self.assertIn('525.00 USD', html)

    def test_escape_customer_and_description(self):
        html, _ = build_quote(dict(client='<script>alert(1)</script>', items=[dict(description='<img src=x>', quantity=1, unit_price=2)]))
        self.assertNotIn('<script>', html)
        self.assertIn('&lt;img src=x&gt;', html)

    def test_half_up_money(self):
        _, total = build_quote(dict(items=[dict(description='Work', quantity=1, unit_price='1.005')]))
        self.assertEqual(total, Decimal('1.01'))

    def test_invalid_inputs(self):
        for data in ([], {}, {'currency': 'GBP', 'items': []}, {'items': [dict(description='x', quantity=-1, unit_price=2)]}, {'items': [dict(description='x', quantity=1, unit_price='NaN')]}):
            with self.subTest(data=data), self.assertRaises(ValueError): build_quote(data)


class BookingTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.store = BookingStore(Path(self.folder.name) / 'bookings.db', now=lambda: datetime(2030, 1, 1, 8, tzinfo=timezone.utc))

    def payload(self, start='2030-01-01T10:00:00+00:00'):
        return dict(service='consultation', customer='Example', starts_at=start)

    def request(self, data, **extra):
        body = json.dumps(data).encode()
        env = dict(REQUEST_METHOD='POST', PATH_INFO='/bookings', CONTENT_TYPE='application/json', CONTENT_LENGTH=str(len(body)), **{'wsgi.input': io.BytesIO(body)})
        env.update(extra)
        status = []
        result = b''.join(application(self.store)(env, lambda code, headers: status.append(code)))
        return status[0], json.loads(result)

    def test_created_and_overlap(self):
        self.assertEqual(self.request(self.payload())[0], '201 Created')
        self.assertEqual(self.request(self.payload())[0], '409 Conflict')

    def test_adjacent_allowed(self):
        self.store.book(self.payload())
        self.store.book(self.payload('2030-01-01T10:30:00+00:00'))

    def test_timezone_normalized(self):
        booking = self.store.book(self.payload('2030-01-01T12:00:00+02:00'))
        self.assertEqual(booking['starts_at'], '2030-01-01T10:00:00+00:00')

    def test_concurrent_collision(self):
        def attempt(_):
            try: self.store.book(self.payload()); return 'created'
            except ConflictError: return 'conflict'
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(list(pool.map(attempt, range(2))), ['created', 'conflict'])

    def test_customer_is_parameterized(self):
        data = self.payload()
        data['customer'] = "'); DROP TABLE bookings;--"
        self.store.book(data)
        with self.store.connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM bookings').fetchone()[0], 1)

    def test_invalid_body(self):
        for data in ([], self.payload('2030-01-01T10:00:00'), dict(self.payload(), service={}), dict(self.payload(), customer=12), self.payload('9999-12-31T23:59:00+00:00'), self.payload('9999-12-31T23:59:00-12:00')):
            with self.subTest(data=data): self.assertEqual(self.request(data)[0], '400 Bad Request')

    def test_wrong_content_type(self):
        self.assertEqual(self.request(self.payload(), CONTENT_TYPE='text/plain')[0], '400 Bad Request')

    def test_oversized_body(self):
        self.assertEqual(self.request(self.payload(), CONTENT_LENGTH='9000')[0], '400 Bad Request')

    def test_health_and_unknown(self):
        self.assertEqual(self.request({}, REQUEST_METHOD='GET', PATH_INFO='/health')[1], {'status': 'ok'})
        self.assertEqual(self.request({}, REQUEST_METHOD='GET', PATH_INFO='/missing')[0], '404 Not Found')


class WatchTests(unittest.TestCase):
    def response(self):
        response = MagicMock()
        response.status = 200
        response.geturl.return_value = 'https://example.com/'
        response.__enter__.return_value = response
        return response

    def test_success(self):
        with patch('urllib.request.urlopen', return_value=self.response()) as call:
            self.assertTrue(check_url('https://example.com')['ok'])
            self.assertEqual(call.call_args.args[0].method, 'HEAD')

    def test_head_fallback(self):
        response = self.response()
        with patch('urllib.request.urlopen', side_effect=[HTTPError('https://example.com', 405, '', {}, None), response]):
            self.assertTrue(check_url('https://example.com')['ok'])
            response.read.assert_called_once_with(1024)

    def test_http_failure(self):
        with patch('urllib.request.urlopen', side_effect=HTTPError('https://example.com', 503, '', {}, None)):
            self.assertEqual(check_url('https://example.com')['status'], 503)

    def test_connection_failure(self):
        with patch('urllib.request.urlopen', side_effect=URLError('unavailable')):
            self.assertFalse(check_url('https://example.com')['ok'])

    def test_invalid_urls(self):
        for url in ('file:///etc/passwd', 'https://user:pass@example.com', 'example.com'):
            with self.subTest(url=url), self.assertRaises(ValueError): check_url(url)

    def test_limits(self):
        with self.assertRaises(ValueError): check_many([])
        with self.assertRaises(ValueError): check_many(['https://example.com'] * 21)
        with self.assertRaises(ValueError): check_url('https://example.com', 31)


if __name__ == '__main__':
    unittest.main()
