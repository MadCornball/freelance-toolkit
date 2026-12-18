import argparse
import hmac
import os
import secrets
import socket
from pathlib import Path
from wsgiref.simple_server import make_server
from projects.web_support import asset, json_body, respond
from .service import History, Monitor, TargetPolicy


def application(monitor, token):
    root = Path(__file__).with_name('ui')
    def app(environ, start_response):
        method,path = environ.get('REQUEST_METHOD'),environ.get('PATH_INFO')
        if method=='GET' and path in ('/','/index.html','/app.js','/model.js'):
            return asset(start_response,root,'index.html' if path=='/' else path[1:],backend=True)
        if method=='GET' and path=='/business-ui.css':
            return asset(start_response,root.parents[1],'business-ui.css')
        if not hmac.compare_digest(environ.get('HTTP_AUTHORIZATION',''),'Bearer '+token):
            return respond(start_response,{'error':'Local administrator key required'},'401 Unauthorized')
        try:
            if method=='GET' and path=='/api/history':
                return respond(start_response,{'runs':monitor.history.list(),'allowed_hosts':sorted(monitor.policy.hosts)})
            if method=='POST' and path=='/api/check':
                data=json_body(environ,8192)
                return respond(start_response,monitor.run(data.get('urls'),data.get('timeout',5)),'201 Created')
            return respond(start_response,{'error':'Not found'},'404 Not Found')
        except PermissionError as error:
            return respond(start_response,{'error':str(error)},'403 Forbidden')
        except (ValueError,UnicodeError,socket.gaierror) as error:
            return respond(start_response,{'error':str(error)},'400 Bad Request')
        except RuntimeError as error:
            return respond(start_response,{'error':str(error)},'429 Too Many Requests')
    return app


def main():
    parser=argparse.ArgumentParser(description='Local allowlisted website checks and SQLite history.')
    parser.add_argument('--allow-host',action='append',required=True)
    parser.add_argument('--db',type=Path,default=Path('site-watch.sqlite3'))
    parser.add_argument('--port',type=int,default=8003)
    args=parser.parse_args()
    token=os.environ.get('SITE_WATCH_TOKEN') or secrets.token_urlsafe(32)
    if len(token)<24:parser.error('SITE_WATCH_TOKEN must have at least 24 characters')
    try:monitor=Monitor(TargetPolicy(args.allow_host),History(args.db))
    except ValueError as error:parser.error(str(error))
    with make_server('127.0.0.1',args.port,application(monitor,token)) as server:
        print(f'Local monitor: http://127.0.0.1:{args.port}',flush=True)
        print(f'Administrator key (keep private): {token}',flush=True)
        server.serve_forever()


if __name__=='__main__':main()
