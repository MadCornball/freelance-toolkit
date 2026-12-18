import argparse
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from wsgiref.simple_server import make_server
from urllib.parse import parse_qs

from projects.web_support import asset, json_body, respond

SERVICES = {'consultation': 30, 'implementation-review': 60}


class ConflictError(ValueError):
    pass


class BookingStore:
    def __init__(self, path, now=None):
        self.path = str(path)
        self.now = now or (lambda: datetime.now(timezone.utc))
        with self.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS bookings (id TEXT PRIMARY KEY, service TEXT NOT NULL, customer TEXT NOT NULL, starts_at TEXT NOT NULL, ends_at TEXT NOT NULL)')
            db.execute('CREATE INDEX IF NOT EXISTS booking_interval ON bookings(starts_at, ends_at)')
            columns = {row[1] for row in db.execute('PRAGMA table_info(bookings)')}
            if 'status' not in columns:
                db.execute("ALTER TABLE bookings ADD COLUMN status TEXT NOT NULL DEFAULT 'active'")
            if 'management_hash' not in columns:
                db.execute("ALTER TABLE bookings ADD COLUMN management_hash TEXT NOT NULL DEFAULT ''")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def interval(self, service, value):
        if not isinstance(service, str) or service not in SERVICES:
            raise ValueError('Unsupported service')
        try:
            start = datetime.fromisoformat(value)
            if start.tzinfo is None or start.utcoffset() is None:
                raise ValueError('A timezone is required')
            start = start.astimezone(timezone.utc)
            end = start + timedelta(minutes=SERVICES[service])
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError('Use an ISO datetime with a timezone in the supported date range') from error
        if start <= self.now() or start.date() > self.now().date() + timedelta(days=90) or start.weekday() >= 5 or start.hour < 9 or end.date() != start.date() or end.time() > time(17) or start.minute not in (0, 30) or start.second or start.microsecond:
            raise ValueError('Choose a future weekday slot within 90 days, 09:00–17:00 UTC, in 30-minute steps')
        return start.isoformat(), end.isoformat()

    def book(self, data):
        service, customer = data.get('service'), data.get('customer', '')
        if not isinstance(service, str) or service not in SERVICES or not isinstance(customer, str) or not 1 <= len(customer.strip()) <= 80:
            raise ValueError('Provide a supported service and a customer name (1–80 characters)')
        customer = customer.strip()
        start, end = self.interval(service, data.get('starts_at'))
        token = secrets.token_urlsafe(32)
        booking = dict(id=str(uuid.uuid4()), service=service, customer=customer,
                       starts_at=start, ends_at=end)
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            overlap = db.execute("SELECT id FROM bookings WHERE status='active' AND starts_at < ? AND ends_at > ?",
                                 (booking['ends_at'], booking['starts_at'])).fetchone()
            if overlap:
                raise ConflictError('This time interval is already booked')
            db.execute("INSERT INTO bookings (id,service,customer,starts_at,ends_at,status,management_hash) VALUES (:id,:service,:customer,:starts_at,:ends_at,'active',:management_hash)", dict(booking, management_hash=hashlib.sha256(token.encode()).hexdigest()))
        return dict(booking, status='active', management_token=token)

    def available(self, service, day):
        try:
            target = date.fromisoformat(day)
        except (TypeError, ValueError) as error:
            raise ValueError('Use an ISO date') from error
        if service not in SERVICES or not self.now().date() <= target <= self.now().date() + timedelta(days=90):
            raise ValueError('Choose a service and date within the next 90 days')
        slots = []
        with self.connect() as db:
            for minutes in range(9*60, 17*60, 30):
                candidate = datetime.combine(target, time(minutes//60, minutes%60), tzinfo=timezone.utc)
                try:
                    start, end = self.interval(service, candidate.isoformat())
                except ValueError:
                    continue
                if not db.execute("SELECT id FROM bookings WHERE status='active' AND starts_at < ? AND ends_at > ?", (end, start)).fetchone():
                    slots.append(start)
        return slots

    def list_bookings(self):
        with self.connect() as db:
            return [dict(row) for row in db.execute('SELECT id,service,customer,starts_at,ends_at,status FROM bookings ORDER BY starts_at DESC LIMIT 200')]

    def cancel(self, booking_id, token=None, admin=False):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM bookings WHERE id=?', (booking_id,)).fetchone()
            if not row or (not admin and (not isinstance(token, str) or not hmac.compare_digest(row['management_hash'], hashlib.sha256(token.encode()).hexdigest()))):
                raise PermissionError('Booking or management token not found')
            db.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (booking_id,))
        return {'id': booking_id, 'status': 'cancelled'}

    def reschedule(self, booking_id, starts_at):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute("SELECT * FROM bookings WHERE id=? AND status='active'", (booking_id,)).fetchone()
            if not row:
                raise ValueError('Active booking not found')
            start, end = self.interval(row['service'], starts_at)
            if db.execute("SELECT id FROM bookings WHERE status='active' AND id<>? AND starts_at < ? AND ends_at > ?", (booking_id, end, start)).fetchone():
                raise ConflictError('This time interval is already booked')
            db.execute('UPDATE bookings SET starts_at=?,ends_at=? WHERE id=?', (start, end, booking_id))
        return dict(id=booking_id, starts_at=start, ends_at=end, status='active')


def application(store, admin_token=None):
    def app(environ, start_response):
        method, path = environ.get('REQUEST_METHOD'), environ.get('PATH_INFO')
        root = Path(__file__).with_name('ui')
        if method == 'GET' and path in ('/', '/index.html', '/app.js', '/demo.js'):
            return asset(start_response, root, 'index.html' if path == '/' else path[1:], backend=True)
        if method == 'GET' and path == '/business-ui.css':
            return asset(start_response, root.parents[1], 'business-ui.css')
        if path and path.startswith('/api/'):
            try:
                if path.startswith('/api/admin/'):
                    supplied = environ.get('HTTP_AUTHORIZATION', '')
                    if not admin_token or not hmac.compare_digest(supplied, 'Bearer ' + admin_token):
                        return respond(start_response, {'error': 'Administrator key required'}, '401 Unauthorized')
                if method == 'GET' and path == '/api/availability':
                    query = parse_qs(environ.get('QUERY_STRING', ''))
                    return respond(start_response, {'slots': store.available(query.get('service', [''])[0], query.get('date', [''])[0])})
                if method == 'GET' and path == '/api/admin/bookings':
                    return respond(start_response, {'bookings': store.list_bookings()})
                if method == 'POST' and path == '/api/bookings':
                    return respond(start_response, store.book(json_body(environ, 8192)), '201 Created')
                parts = path.strip('/').split('/')
                if method == 'POST' and len(parts) == 5 and parts[:3] == ['api', 'admin', 'bookings']:
                    data = json_body(environ, 8192)
                    if parts[4] == 'cancel':
                        return respond(start_response, store.cancel(parts[3], admin=True))
                    if parts[4] == 'reschedule':
                        return respond(start_response, store.reschedule(parts[3], data.get('starts_at')))
                if method == 'POST' and len(parts) == 4 and parts[:2] == ['api', 'bookings'] and parts[3] == 'cancel':
                    return respond(start_response, store.cancel(parts[2], token=json_body(environ, 8192).get('management_token')))
                return respond(start_response, {'error': 'Not found'}, '404 Not Found')
            except ConflictError as error:
                return respond(start_response, {'error': str(error)}, '409 Conflict')
            except PermissionError as error:
                return respond(start_response, {'error': str(error)}, '403 Forbidden')
            except (ValueError, UnicodeError) as error:
                return respond(start_response, {'error': str(error)}, '400 Bad Request')
        code, result = '404 Not Found', {'error': 'Not found'}
        if method == 'GET' and path == '/health':
            code, result = '200 OK', {'status': 'ok'}
        elif method == 'GET' and path == '/services':
            code, result = '200 OK', {'services': SERVICES}
        elif method == 'POST' and path == '/bookings':
            try:
                data = json_body(environ, 8192)
                result, code = store.book(data), '201 Created'
            except ConflictError as error:
                code, result = '409 Conflict', {'error': str(error)}
            except PermissionError as error:
                code, result = '403 Forbidden', {'error': str(error)}
            except (ValueError, UnicodeError) as error:
                code, result = '400 Bad Request', {'error': str(error)}
        return respond(start_response, result, code)
    return app


def main():
    parser = argparse.ArgumentParser(description='Local booking application. Do not expose the development server publicly.')
    parser.add_argument('--db', type=Path, default=Path('bookings.sqlite3'))
    parser.add_argument('--port', type=int, default=8002)
    args = parser.parse_args()
    token = os.environ.get('BOOKING_ADMIN_TOKEN') or secrets.token_urlsafe(32)
    if len(token) < 24:
        parser.error('BOOKING_ADMIN_TOKEN must have at least 24 characters')
    with make_server('127.0.0.1', args.port, application(BookingStore(args.db), token)) as server:
        print(f'Local demo: http://127.0.0.1:{args.port}', flush=True)
        print(f'Administrator key (keep private): {token}', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
