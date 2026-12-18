"""Local file comparison UI. Bind loopback only; uploaded files stay in memory."""
import argparse
import base64
import binascii
from pathlib import Path
from wsgiref.simple_server import make_server

from projects.web_support import asset, json_body, respond
from .workbooks import audit, normalize, read_table

ROOT = Path(__file__).with_name('ui')


def unpack(data):
    if not isinstance(data, dict) or not isinstance(data.get('name'), str) or not isinstance(data.get('content'), str):
        raise ValueError('Provide a filename and base64 content')
    try:
        content = base64.b64decode(data['content'], validate=True)
    except (ValueError, binascii.Error) as error:
        raise ValueError('Invalid file encoding') from error
    return read_table(data['name'], content)


def application(environ, start_response):
    path, method = environ.get('PATH_INFO'), environ.get('REQUEST_METHOD')
    try:
        if method == 'GET' and path in ('/', '/index.html', '/app.js'):
            return asset(start_response, ROOT, 'index.html' if path == '/' else path[1:], backend=True)
        if method == 'GET' and path == '/business-ui.css':
            return asset(start_response, ROOT.parents[1], 'business-ui.css')
        if method == 'GET' and path == '/data.js':
            return asset(start_response, ROOT, 'data.js')
        if method == 'GET' and path == '/sales-dashboard/data.js':
            return asset(start_response, ROOT.parents[1] / 'sales-dashboard', 'data.js')
        if method == 'POST' and path == '/api/inspect':
            header, rows = unpack(json_body(environ))
            return respond(start_response, {'headers': header, 'count': len(rows), 'preview': rows[:3]})
        if method == 'POST' and path == '/api/compare':
            data = json_body(environ)
            current = normalize(*unpack(data.get('current')), data.get('current_mapping'))
            supplier = normalize(*unpack(data.get('supplier')), data.get('supplier_mapping'))
            return respond(start_response, audit(current, supplier))
        return respond(start_response, {'error': 'Not found'}, '404 Not Found')
    except PermissionError as error:
        return respond(start_response, {'error': str(error)}, '403 Forbidden')
    except (ValueError, UnicodeError, TypeError) as error:
        return respond(start_response, {'error': str(error)}, '400 Bad Request')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8001)
    args = parser.parse_args()
    with make_server('127.0.0.1', args.port, application) as server:
        print(f'Price Audit: http://127.0.0.1:{args.port}', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
