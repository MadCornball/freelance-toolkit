import argparse
import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit


def check_url(url, timeout=5, opener=None):
    parsed = urlsplit(url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('Use an HTTP(S) URL without embedded credentials')
    if not 0 < timeout <= 30:
        raise ValueError('Timeout must be between 0 and 30 seconds')
    started = time.monotonic()
    result = {'url': url, 'ok': False, 'status': None, 'final_url': None, 'error': None}
    for method in ('HEAD', 'GET'):
        try:
            request = urllib.request.Request(url, method=method, headers={'User-Agent': 'FreelanceToolkit-SiteWatch/1.0'})
            with (opener.open(request, timeout=timeout) if opener else urllib.request.urlopen(request, timeout=timeout)) as response:
                result.update(status=response.status, final_url=response.geturl(), ok=200 <= response.status < 400)
                if method == 'GET':
                    response.read(1024)  # Never download a complete page or large file.
            break
        except urllib.error.HTTPError as error:
            if method == 'HEAD' and error.code in (405, 501):
                continue
            result.update(status=error.code, error=f'HTTP {error.code}')
            break
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            result['error'] = type(error).__name__
            break
    result['duration_ms'] = round((time.monotonic() - started) * 1000)
    return result


def check_many(urls, timeout=5):
    if not 1 <= len(urls) <= 20:
        raise ValueError('Provide between 1 and 20 URLs')
    with ThreadPoolExecutor(max_workers=min(4, len(urls))) as pool:
        results = list(pool.map(lambda url: check_url(url, timeout), urls))
    return {'checks': results, 'summary': {'total': len(results), 'healthy': sum(r['ok'] for r in results)}}


def main():
    parser = argparse.ArgumentParser(description='One-shot HTTP availability report. TLS verification stays enabled.')
    parser.add_argument('--url', action='append', required=True)
    parser.add_argument('--timeout', type=float, default=5)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        report = check_many(args.url, args.timeout)
    except ValueError as error:
        parser.error(str(error))
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report['summary']))
    return 0 if report['summary']['healthy'] == report['summary']['total'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
