"""Small WSGI helpers shared by the local portfolio applications."""
import json
from pathlib import Path
from urllib.parse import urlsplit


def json_body(environ, limit=6 * 1024 * 1024):
    length = int(environ.get('CONTENT_LENGTH') or 0)
    if not 0 < length <= limit:
        raise ValueError('Request body exceeds the allowed size or is empty')
    if environ.get('CONTENT_TYPE', '').split(';')[0] != 'application/json':
        raise ValueError('Content-Type must be application/json')
    origin = environ.get('HTTP_ORIGIN')
    if origin and urlsplit(origin).netloc != environ.get('HTTP_HOST'):
        raise PermissionError('Cross-origin requests are not allowed')
    data = json.loads(environ['wsgi.input'].read(length))
    if not isinstance(data, dict):
        raise ValueError('Expected a JSON object')
    return data


def respond(start_response, data, status='200 OK', content_type='application/json; charset=utf-8'):
    body = json.dumps(data).encode() if content_type.startswith('application/json') else data
    start_response(status, [('Content-Type', content_type), ('Content-Length', str(len(body))),
        ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff'),
        ('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")])
    return [body]


def asset(start_response, root, name, backend=False):
    # Callers pass allowlisted names, never a user-supplied filesystem path.
    types = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8'}
    content = (Path(root) / name).read_bytes()
    if backend and name.endswith('.html'):
        content = content.replace(b'data-mode="demo"', b'data-mode="server"')
    return respond(start_response, content, content_type=types[Path(name).suffix])
