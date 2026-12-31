"""Exercise the actual local CLI and command dispatch without running Docker."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from tools import ci

SHA = 'a' * 40
MANIFEST = ci.ROOT / 'tests/suites.json'
ENTRIES = json.loads(MANIFEST.read_text())['entrypoints']


class RunnerTests(unittest.TestCase):
    def invoke(self, *targets, workers=4, fail='', wait_for_static=False):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name)
        output = io.StringIO()
        calls = []
        commands = []
        verified = threading.Event()
        ready = threading.Event()

        def capture(args, **kwargs):
            calls.append(args)
            if args[:2] == ['git', 'rev-parse']:
                return SHA + '\n'
            if args[:2] == ['git', 'status']:
                return b''
            if 'archive' in args:
                self.assertEqual(args[-1], SHA)
                return b'archive'
            if args[:2] == ['docker', 'info']:
                return f'{workers+4} {32*2**30}'.encode()
            self.assertEqual(args[:3], ['docker', 'build', '-q'])
            if fail == 'build':
                raise subprocess.CalledProcessError(1, args, stderr='private diagnostic')
            return 'sha256:test-image'

        def execute(args, **kwargs):
            if args[0] == 'tar':
                self.assertEqual(kwargs['input'], b'archive')
                (args[-1]/'tests').mkdir()
                shutil.copy(MANIFEST, args[-1]/'tests')
            elif 'stdout' in kwargs:
                job = Path(kwargs['stdout'].name).stem
                if job == 'static':
                    ready.set()
                if job == 'provenance':
                    if wait_for_static:
                        self.assertTrue(ready.wait(2), 'worker occupied by unverified consumer')
                    if fail != 'provenance':
                        verified.set()
                elif any(e['job'] == job and 'update_provenance.py' in e['path'] for e in ENTRIES):
                    self.assertTrue(verified.is_set())
                    if job.startswith('uninstall_'):
                        self.assertTrue(any(arg.endswith(':/evidence:ro') for arg in args))
                commands.append((job, args[-1].splitlines()))
                return subprocess.CompletedProcess(args, int(job == fail))
            return subprocess.CompletedProcess(args, 0)

        with (patch.object(Path, 'home', return_value=home),
              patch.object(sys, 'argv', ['ci.py', *targets]),
              patch.object(ci.ci_manifest, 'check'),
              patch.object(subprocess, 'check_output', capture),
              patch.object(subprocess, 'run', execute),
              redirect_stdout(output), redirect_stderr(output)):
            status = ci.main()
        self.assertEqual(sum('archive' in args for args in calls), 1)
        self.assertEqual(sum(args[1] == 'build' for args in calls), 1)
        self.assertFalse(any(p.is_dir() for p in (home/'.cache').iterdir()))
        self.assertIn(SHA, output.getvalue())
        return status, commands, output.getvalue()

    def test_exact_local_commands(self):
        all_jobs = {entry['job'] for entry in ENTRIES} - {'scope', 'identity', 'required'}
        for target, jobs in [('full', all_jobs), ('fast', {'static', 'contracts', 'regression'}),
                             ('nginx_1', {'nginx_1'})]:
            status, commands, output = self.invoke(target)
            self.assertEqual(status, 0)
            expected = [e['command'] for e in ENTRIES if e['job'] in jobs]
            if target == 'full':
                proof = next(c for c in expected if 'update_provenance.py' in c)
                expected = [c for c in expected if c != proof] + [proof]
                jobs = jobs | {'provenance'}
            self.assertCountEqual([job for job, _ in commands], jobs)
            actual = [c for _, lines in commands for c in lines if 'tests/' in c and not c.startswith('echo ')]
            self.assertCountEqual(actual, expected)
            for job in jobs:
                self.assertIn('PASS ' + job + ' ', output)

    def test_provenance_failure_and_fresh_targeted_retry(self):
        retry = 'uninstall_standard_2 uninstall_includes_2'
        for workers in (1, 2, 3):
            status, commands, output = self.invoke(*retry.split(), 'static', 'static', workers=workers,
                                                   fail='provenance', wait_for_static=workers > 1)
            self.assertEqual(status, 1)
            self.assertCountEqual([j for j, _ in commands], ['provenance', 'static'])
            for text in ('FAIL provenance ', 'PASS static ', 'BLOCKED uninstall_standard_2 ',
                         'BLOCKED uninstall_includes_2 ', 'python3 tools/ci.py ' + retry,
                         f'workers={workers}', 'prepared=', 'total='):
                self.assertIn(text, output)
        status, commands, output = self.invoke(*retry.split(), 'uninstall_standard_2')
        self.assertEqual(status, 0)
        self.assertCountEqual([j for j, _ in commands], ['provenance', *retry.split()])
        self.assertNotIn('PASS full', output)

    def test_full_does_not_starve_static_behind_unverified_consumers(self):
        for workers in (2, 4, 8):
            with self.subTest(workers=workers):
                status, _, _ = self.invoke('full', workers=workers, wait_for_static=True)
                self.assertEqual(status, 0)

    def test_failed_preparation_blocks_all_requested_jobs(self):
        status, commands, output = self.invoke('static', 'contracts', fail='build')
        self.assertEqual((status, commands), (1, []))
        self.assertNotIn('private diagnostic', output)
        for job in ('static', 'contracts'):
            self.assertIn(f'BLOCKED {job} 0.0s', output)
        self.assertIn('python3 tools/ci.py static contracts', output)

    def test_individual_failure(self):
        status, _, output = self.invoke('static', 'contracts', fail='contracts')
        self.assertEqual(status, 1)
        self.assertIn('python3 tools/ci.py contracts', output)
        self.assertIn('PASS static ', output)

    def test_invalid_selection_precedes_preparation(self):
        for args in (['unknown'], ['static', 'unknown'], ['fast', 'full'], ['full', 'static'], ['static', 'fast']):
            with (patch.object(sys, 'argv', ['ci.py', *args]), redirect_stderr(io.StringIO()),
                  patch.object(subprocess, 'check_output') as process, self.assertRaises(SystemExit)):
                ci.main()
            process.assert_not_called()
