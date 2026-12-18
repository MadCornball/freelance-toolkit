import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request
from projects.quote_builder.__main__ import build_quote
from projects.site_watch.service import TargetPolicy, SafeRedirect, History, Monitor
from projects.site_watch.web import application
from test_business_apps import request

PUBLIC = [(2,1,6,'',('93.184.216.34',443))]


class QuoteEditorTests(unittest.TestCase):
    def data(self, **extra):
        return dict(items=[dict(description='Work',quantity='1.5',unit_price='1.005')],**extra)

    def test_fractional_total_and_metadata(self):
        html,total=build_quote(self.data(reference='REF-1',notes='<script>x</script>',theme='navy',valid_until='2027-01-01'))
        self.assertEqual(str(total),'1.52')
        self.assertIn('REF-1',html)
        self.assertIn('&lt;script&gt;',html)
        self.assertNotIn('<script>',html)

    def test_invalid_fields(self):
        for extra in ({'theme':'invalid'},{'valid_until':'2026-02-30'},{'client':{}},{'notes':'a'*2001}):
            with self.subTest(extra=extra),self.assertRaises(ValueError):build_quote(self.data(**extra))

    def test_zero_rounded_rate_and_overprecision(self):
        for quantity,rate in [('1','0.001'),('1.0001','1'),('1','1.0001')]:
            with self.subTest(quantity=quantity,rate=rate),self.assertRaises(ValueError):build_quote({'items':[dict(description='Work',quantity=quantity,unit_price=rate)]})


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'history.sqlite3'
        self.history=History(self.path)
        self.policy=TargetPolicy(['example.com'])
        self.clock=[100.0]
        self.checker=lambda url,timeout:dict(url=url,ok=True,status=200,final_url=url,error=None,duration_ms=123)
        self.monitor=Monitor(self.policy,self.history,self.checker,lambda:self.clock[0])

    @patch('socket.getaddrinfo',return_value=PUBLIC)
    def test_allowed_public_target(self,_):
        self.assertEqual(self.policy.validate('https://example.com/health'),'https://example.com/health')

    def test_disallowed_hosts_credentials_query_and_ports(self):
        for url in ('https://evil.example','https://user:pass@example.com','https://example.com/?key=x','http://example.com:8000','file:///etc/passwd'):
            with self.subTest(url=url),self.assertRaises(ValueError):self.policy.validate(url)

    def test_private_and_mixed_dns_blocked(self):
        for address in ('127.0.0.1','10.0.0.1','169.254.169.254','::1','fe80::1'):
            with self.subTest(address=address),patch('socket.getaddrinfo',return_value=PUBLIC+[(2,1,6,'',(address,443))]),self.assertRaises(ValueError):self.policy.validate('https://example.com')

    @patch('socket.getaddrinfo',return_value=PUBLIC)
    def test_redirects_cannot_escape_allowlist(self,_):
        redirect=SafeRedirect(self.policy)
        with self.assertRaises(ValueError):redirect.redirect_request(Request('https://example.com'),None,302,'',{},'https://evil.example/')

    @patch('socket.getaddrinfo',return_value=PUBLIC)
    def test_run_persistence_cooldown_and_recovery(self,_):
        record=self.monitor.run(['https://example.com'])
        self.assertEqual(record['mode'],'local-http')
        self.assertEqual(History(self.path).list()[0]['id'],record['id'])
        with self.assertRaises(RuntimeError):self.monitor.run(['https://example.com'])
        self.clock[0]+=31
        self.assertEqual(self.monitor.run(['https://example.com'])['summary']['healthy'],1)

    def test_history_retains_latest_100_runs(self):
        for _ in range(102):self.history.save({'checks':[],'summary':{'total':0,'healthy':0}})
        self.assertEqual(len(self.history.list()),100)

    def test_bad_count_and_timeout(self):
        for urls,timeout in [([],5),(['https://example.com']*2,5),(['https://example.com'],100),(['https://example.com'],True)]:
            with self.subTest(urls=urls,timeout=timeout),self.assertRaises(ValueError):self.monitor.run(urls,timeout)

    @patch('socket.getaddrinfo',return_value=PUBLIC)
    def test_routes_authentication_origin_and_real_mode_label(self,_):
        app=application(self.monitor,'test-only-local-monitor-key')
        self.assertIn(b'data-mode="server"',request(app,'/')[1])
        self.assertEqual(request(app,'/api/history')[0],'401 Unauthorized')
        headers={'HTTP_AUTHORIZATION':'Bearer test-only-local-monitor-key'}
        self.assertEqual(request(app,'/api/check','POST',{'urls':['https://example.com']},HTTP_ORIGIN='https://evil.example',**headers)[0],'403 Forbidden')
        self.assertEqual(request(app,'/api/check','POST',{'urls':['https://example.com']},**headers)[0],'201 Created')
        self.assertEqual(request(app,'/api/check','POST',{'urls':['https://example.com']},**headers)[0],'429 Too Many Requests')
        self.assertEqual(request(app,'/api/history',**headers)[0],'200 OK')
