import argparse
import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from wsgiref.simple_server import make_server

SERVICES = {'consultation': 30, 'implementation-review': 60}


class ConflictError(ValueError):
    pass


class BookingStore:
    def __init__(self, path):
        self.path = str(path)
        with self.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS bookings (id TEXT PRIMARY KEY, service TEXT NOT NULL, customer TEXT NOT NULL, starts_at TEXT NOT NULL, ends_at TEXT NOT NULL)')
            db.execute('CREATE INDEX IF NOT EXISTS booking_interval ON bookings(starts_at, ends_at)')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def book(self, data):
        service, customer = data.get('service'), data.get('customer', '')
        if not isinstance(service, str) or service not in SERVICES or not isinstance(customer, str) or not 1 <= len(customer.strip()) <= 80:
            raise ValueError('Provide a supported service and a customer name (1–80 characters)')
        customer = customer.strip()
        try:
            start = datetime.fromisoformat(data['starts_at'])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError('starts_at must be an ISO datetime with a timezone') from error
        if start.tzinfo is None or start.utcoffset() is None:
            raise ValueError('A timezone is required')
        try:
            start = start.astimezone(timezone.utc)
            end = start + timedelta(minutes=SERVICES[service])
        except OverflowError as error:
            raise ValueError('Booking date is out of range') from error
        booking = dict(id=str(uuid.uuid4()), service=service, customer=customer,
                       starts_at=start.isoformat(), ends_at=end.isoformat())
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            overlap = db.execute('SELECT id FROM bookings WHERE starts_at < ? AND ends_at > ?',
                                 (booking['ends_at'], booking['starts_at'])).fetchone()
            if overlap:
                raise ConflictError('This time interval is already booked')
            db.execute('INSERT INTO bookings VALUES (:id,:service,:customer,:starts_at,:ends_at)', booking)
        return booking


def application(store):
    def app(environ, start_response):
        method, path = environ.get('REQUEST_METHOD'), environ.get('PATH_INFO')
        code, result = '404 Not Found', {'error': 'Not found'}
        if method == 'GET' and path == '/health':
            code, result = '200 OK', {'status': 'ok'}
        elif method == 'GET' and path == '/services':
            code, result = '200 OK', {'services': SERVICES}
        elif method == 'POST' and path == '/bookings':
            try:
                length = int(environ.get('CONTENT_LENGTH') or '0')
                if not 0 < length <= 8192:
                    raise ValueError('JSON body must be between 1 and 8192 bytes')
                if environ.get('CONTENT_TYPE', '').split(';')[0] != 'application/json':
                    raise ValueError('Content-Type must be application/json')
                data = json.loads(environ['wsgi.input'].read(length))
                if not isinstance(data, dict):
                    raise ValueError('Expected a JSON object')
                result, code = store.book(data), '201 Created'
            except ConflictError as error:
                code, result = '409 Conflict', {'error': str(error)}
            except (ValueError, UnicodeError) as error:
                code, result = '400 Bad Request', {'error': str(error)}
        body = json.dumps(result).encode()
        start_response(code, [('Content-Type', 'application/json; charset=utf-8'),
                              ('Content-Length', str(len(body))), ('Cache-Control', 'no-store')])
        return [body]
    return app


def main():
    parser = argparse.ArgumentParser(description='Local demo API. No authentication; do not expose publicly.')
    parser.add_argument('--db', type=Path, default=Path('bookings.sqlite3'))
    parser.add_argument('--port', type=int, default=8002)
    args = parser.parse_args()
    with make_server('127.0.0.1', args.port, application(BookingStore(args.db))) as server:
        print(f'Local demo: http://127.0.0.1:{args.port}', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
