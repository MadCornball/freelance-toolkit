"""Allowlisted local monitoring with bounded history; not a public fetch service."""
import ipaddress
import json
import socket
import sqlite3
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener
from .__main__ import check_url


class TargetPolicy:
    def __init__(self, hosts):
        self.hosts = {host.strip().lower() for host in hosts}
        if not self.hosts or any(not host or '/' in host or ':' in host or '*' in host for host in self.hosts):
            raise ValueError('Configure exact hostnames without scheme, ports or wildcards')

    def validate(self, url):
        if not isinstance(url, str) or len(url) > 500:
            raise ValueError('URL must be at most 500 characters')
        parsed = urlsplit(url)
        if parsed.scheme not in ('http','https') or parsed.username or parsed.password or parsed.hostname not in self.hosts or parsed.query or parsed.fragment or parsed.port not in (None,80,443):
            raise ValueError('Use an allowlisted HTTP(S) hostname, standard port and no credentials, query or fragment')
        addresses = socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme=='https' else 80), type=socket.SOCK_STREAM)
        if not addresses or any(not ipaddress.ip_address(item[4][0]).is_global for item in addresses):
            raise ValueError('Private, loopback and non-global IP destinations are blocked')
        return url


class SafeRedirect(HTTPRedirectHandler):
    max_redirections = 3
    max_repeats = 2

    def __init__(self, policy):
        super().__init__()
        self.policy = policy

    def redirect_request(self, request, fp, code, message, headers, new_url):
        self.policy.validate(new_url)
        return super().redirect_request(request, fp, code, message, headers, new_url)


class History:
    def __init__(self, path):
        self.path = str(path)
        with self.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, report TEXT NOT NULL)')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    def save(self, report):
        record = dict(report, id=str(uuid.uuid4()), created_at=datetime.now(timezone.utc).isoformat(), mode='local-http')
        with self.connect() as db:
            db.execute('INSERT INTO runs VALUES (?,?,?)', (record['id'],record['created_at'],json.dumps(record)))
            db.execute('DELETE FROM runs WHERE id NOT IN (SELECT id FROM runs ORDER BY created_at DESC LIMIT 100)')
        return record

    def list(self):
        with self.connect() as db:
            return [json.loads(row[0]) for row in db.execute('SELECT report FROM runs ORDER BY created_at DESC LIMIT 100')]


class Monitor:
    def __init__(self, policy, history, checker=None, clock=time.monotonic):
        self.policy, self.history, self.clock = policy, history, clock
        self.checker = checker or self._check
        self.lock = threading.Lock()
        self.last_started = None

    def _check(self, url, timeout):
        started=time.monotonic()
        opener = build_opener(SafeRedirect(self.policy))
        try:
            return check_url(url, timeout, opener)
        except (ValueError, socket.gaierror) as error:
            return dict(url=url,ok=False,status=None,final_url=None,error='Blocked redirect or DNS destination',duration_ms=round((time.monotonic()-started)*1000))

    def run(self, urls, timeout=5):
        if not isinstance(urls,list) or not 1 <= len(urls) <= 5 or any(not isinstance(url,str) for url in urls) or len(set(urls))!=len(urls):
            raise ValueError('Provide 1–5 distinct URL strings')
        if isinstance(timeout,bool) or not isinstance(timeout,(int,float)) or not 0 < timeout <= 10:
            raise ValueError('Timeout must be between 0 and 10 seconds')
        for url in urls:
            self.policy.validate(url)
        # One run at a time, at least 30 seconds apart; no retry storms or polling loop.
        if not self.lock.acquire(blocking=False):
            raise RuntimeError('A check is already running')
        try:
            now = self.clock()
            if self.last_started is not None and now-self.last_started < 30:
                raise RuntimeError('Wait at least 30 seconds between runs')
            self.last_started = now
            with ThreadPoolExecutor(max_workers=min(4,len(urls))) as pool:
                checks = list(pool.map(lambda url:self.checker(url,timeout),urls))
            return self.history.save({'checks':checks,'summary':{'total':len(checks),'healthy':sum(bool(row['ok']) for row in checks)}})
        finally:
            self.lock.release()
