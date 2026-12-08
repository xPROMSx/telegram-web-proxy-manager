import contextlib
import io
import json
import os
import socket
import unittest
import urllib.error
import urllib.request
from unittest import mock

from actions_http import ActionsHTTP, api_json


class ActionsHTTPTests(unittest.TestCase):
    def test_authorization_and_missing_token(self):
        for token in ('fixture-secret', ''):
            request = urllib.request.Request('https://api.github.com/repos/telemt/telemt/releases/tags/3.5.16')
            with self.subTest(token=bool(token)), mock.patch.dict(os.environ, {'TELEMT_TEST_GITHUB_TOKEN': token}), mock.patch('actions_http.s.UpdateHTTP.open', return_value='ok'):
                self.assertEqual(ActionsHTTP.open(request), 'ok')
                self.assertEqual(request.get_header('Authorization'), 'Bearer ' + token if token else None)

    def test_redirect_never_copies_token(self):
        request = urllib.request.Request('https://api.github.com/repos/telemt/telemt/releases/tags/3.5.16')
        with mock.patch.dict(os.environ, {'TELEMT_TEST_GITHUB_TOKEN': 'fixture-secret'}), mock.patch('actions_http.s.UpdateHTTP.open'):
            ActionsHTTP.open(request)
        redirected = urllib.request.HTTPRedirectHandler().redirect_request(request, None, 302, 'Found', {}, 'https://github.com/other')
        self.assertIsNone(redirected.get_header('Authorization'))

    def test_failures_are_safe_and_specific(self):
        cases = [(403, {'X-RateLimit-Remaining': '0', 'X-RateLimit-Reset': '123'}, 'API rate limit exceeded', 'primary rate limit'),
                 (403, {}, 'Resource not accessible by integration', 'other refusal'),
                 (403, {}, 'secondary rate limit', 'secondary rate limit'),
                 (429, {'Retry-After': '60'}, 'slow down', 'Retry-After=60'),
                 (503, {}, 'fixture-secret', 'HTTP 503')]
        for code, headers, message, expected in cases:
            error = urllib.error.HTTPError('https://api.github.com/', code, 'error', headers, io.BytesIO(json.dumps({'message': message}).encode()))
            output = io.StringIO()
            with self.subTest(code=code, expected=expected), mock.patch.object(ActionsHTTP, 'api', side_effect=error), mock.patch.dict(os.environ, {'TELEMT_TEST_GITHUB_TOKEN': 'fixture-secret'}), contextlib.redirect_stderr(output):
                with self.assertRaises(SystemExit): api_json('/releases/tags/3.5.16')
                self.assertIn(expected, output.getvalue())
                self.assertNotIn('fixture-secret', output.getvalue())

    def test_network_and_invalid_responses_fail(self):
        for error in (urllib.error.URLError('fixture-secret'), socket.timeout(), ValueError(), RuntimeError()):
            output = io.StringIO()
            with self.subTest(error=type(error)), mock.patch.object(ActionsHTTP, 'api', side_effect=error), contextlib.redirect_stderr(output):
                with self.assertRaises(SystemExit): api_json('/releases/tags/3.5.16')
                self.assertNotIn('fixture-secret', output.getvalue())
        for value in (None, '', []):
            with self.subTest(value=value), mock.patch.object(ActionsHTTP, 'api', return_value=value), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit): api_json('/releases/tags/3.5.16')

    def test_success(self):
        with mock.patch.object(ActionsHTTP, 'api', return_value={'ok': True}):
            self.assertEqual(api_json('/releases/tags/3.5.16'), {'ok': True})
