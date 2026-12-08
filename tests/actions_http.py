"""Shared Actions authentication and safe diagnostics for official metadata."""
import importlib.util
import json
import os
from pathlib import Path
import re
import socket
import sys
import urllib.error
import urllib.parse

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('provenance_safety', ROOT / 'lib/safety.py')
s = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = s
spec.loader.exec_module(s)


class ActionsHTTP(s.UpdateHTTP):
    @staticmethod
    def open(request):
        token = os.environ.get('TELEMT_TEST_GITHUB_TOKEN')
        if token and urllib.parse.urlsplit(request.full_url).hostname == 'api.github.com':
            request.add_unredirected_header('Authorization', 'Bearer ' + token)
        return s.UpdateHTTP.open(request)


def api_json(suffix):
    try:
        result = ActionsHTTP().api(suffix)
        if not isinstance(result, dict):
            raise ValueError('invalid API object')
        return result
    except urllib.error.HTTPError as error:
        fields = []
        for name in ('X-RateLimit-Remaining', 'X-RateLimit-Reset', 'Retry-After', 'X-GitHub-Request-Id'):
            value = error.headers.get(name, '') if error.headers else ''
            if re.fullmatch(r'[A-Za-z0-9:.-]{1,80}', value) and (not os.environ.get('TELEMT_TEST_GITHUB_TOKEN') or os.environ['TELEMT_TEST_GITHUB_TOKEN'] not in value):
                fields.append(name + '=' + value)
        try:
            message = json.loads(error.read(4096)).get('message', '').lower()
        except (ValueError, AttributeError, UnicodeError, OSError):
            message = ''
        if error.code in (403, 429):
            if error.headers and error.headers.get('X-RateLimit-Remaining') == '0':
                reason = 'primary rate limit'
            elif 'secondary rate limit' in message:
                reason = 'secondary rate limit'
            else:
                reason = 'other refusal'
            if 'resource not accessible by integration' in message:
                reason += ' (resource not accessible by integration)'
            elif 'bad credentials' in message:
                reason += ' (bad credentials)'
        else:
            reason = 'upstream error'
        print(f'GitHub API HTTP {error.code}: {reason}; ' + ', '.join(fields), file=sys.stderr)
    except (socket.timeout, TimeoutError):
        print('GitHub API timeout', file=sys.stderr)
    except urllib.error.URLError:
        print('GitHub API connection failure', file=sys.stderr)
    except Exception:
        print('GitHub API invalid response', file=sys.stderr)
    raise SystemExit(1)


if __name__ == '__main__':
    print(json.dumps(api_json(sys.argv[1])))
