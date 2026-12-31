"""Exercise the actual local CLI and command dispatch without running Docker."""
from contextlib import contextmanager, redirect_stderr, redirect_stdout
import errno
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
LOG_DATA = b'private diagnostic\nRUN tests/preflight.sh\nRUN tests/versions.sh\n'


@contextmanager
def log_faults(job, *faults):
    target = job + '.log'
    original = Path.open

    def partial(lines):
        yield next(lines)
        yield next(lines)
        raise OSError(errno.EIO, 'private diagnostic')

    @contextmanager
    def faulty_open(path, mode='r', **kwargs):
        if mode == 'wb' and 'create' in faults:
            raise OSError(errno.ENOSPC, 'private diagnostic')
        if mode == 'r' and 'read' in faults:
            raise OSError(errno.EIO, 'private diagnostic')
        with original(path, mode, **kwargs) as stream:
            yield partial(stream) if mode == 'r' and 'partial' in faults else stream
        if mode == 'wb' and 'close' in faults:
            raise OSError(errno.EIO, 'private diagnostic')

    def open_log(path, *args, **kwargs):
        return (faulty_open if path.name == target else original)(path, *args, **kwargs)

    operation = 'chmod' if 'chmod' in faults else 'rename'
    save = getattr(Path, operation)

    def save_log(path, *args, **kwargs):
        if path.name == target and operation in faults:
            raise PermissionError('private diagnostic')
        return save(path, *args, **kwargs)

    with patch.object(Path, 'open', open_log), patch.object(Path, operation, save_log):
        yield


class RunnerTests(unittest.TestCase):
    def invoke(self, *targets, workers=4, fail='', wait_for_static=False,
               cleanup='', live=(), code=1, missing_proof_log=False):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name)
        self.cache = home/'.cache'
        failures = set(fail.split())
        published = threading.Event()

        class Output(io.StringIO):
            def flush(self):
                super().flush()
                if live and all(token in self.getvalue() for token in live):
                    published.set()

        output = Output()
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
                if fail == 'info':
                    raise OSError('private diagnostic')
                return f'{workers+4} {32*2**30}'.encode()
            self.assertEqual(args[:3], ['docker', 'build', '-q'])
            if fail == 'spawn':
                raise OSError('private diagnostic')
            if fail == 'build':
                if hasattr(kwargs['stderr'], 'write'):
                    kwargs['stderr'].write(b'private diagnostic')
                raise subprocess.CalledProcessError(1, args, stderr='private diagnostic')
            return 'sha256:test-image'

        def execute(args, **kwargs):
            if args[0] == 'tar':
                self.assertEqual(kwargs['input'], b'archive')
                (args[-1]/'tests').mkdir()
                shutil.copy(MANIFEST, args[-1]/'tests')
            elif '--device=/dev/kvm' in args and fail == 'kvm':
                raise subprocess.CalledProcessError(3, args, stderr='private diagnostic')
            elif 'chown' in args:
                calls.append(args)
                if 'spawn' in cleanup:
                    raise OSError('private diagnostic')
                if 'chown' in cleanup:
                    raise subprocess.CalledProcessError(42, args, stderr='private diagnostic')
            elif 'stdout' in kwargs:
                job = Path(kwargs['stdout'].name).stem
                if job == 'static':
                    ready.set()
                    if live:
                        self.assertTrue(published.wait(2), 'no flushed result while static was running')
                        self.assertNotIn('Retry:', output.getvalue())
                elif live:
                    self.assertTrue(ready.wait(2))
                if args[0] == 'docker':
                    self.assertIn('sha256:test-image', args)
                if job == 'provenance':
                    if wait_for_static:
                        self.assertTrue(ready.wait(2), 'worker occupied by unverified consumer')
                    if 'provenance' not in failures:
                        verified.set()
                elif any(e['job'] == job and 'update_provenance.py' in e['path'] for e in ENTRIES):
                    self.assertTrue(verified.is_set())
                    if job.startswith('uninstall_'):
                        self.assertTrue(any(arg.endswith(':/evidence:ro') for arg in args))
                commands.append((job, args[-1].splitlines()))
                if job in failures:
                    kwargs['stdout'].write(LOG_DATA)
                return subprocess.CompletedProcess(args, code if job in failures else 0)
            return subprocess.CompletedProcess(args, 0)

        remove = tempfile.TemporaryDirectory.cleanup

        def finish(directory):
            remove(directory)
            if 'remove' in cleanup:
                raise PermissionError('private diagnostic')

        with (patch.object(tempfile.TemporaryDirectory, 'cleanup', finish),
              patch.object(Path, 'home', return_value=home),
              patch.object(sys, 'argv', ['ci.py', *targets]),
              patch.object(ci.ci_manifest, 'check'),
              patch.object(subprocess, 'check_output', capture),
              patch.object(subprocess, 'run', execute),
              redirect_stdout(output), redirect_stderr(output)):
            status = ci.main()
        self.assertEqual(sum('archive' in args for args in calls), 1)
        self.assertEqual(sum(args[1] == 'build' for args in calls), int(fail != 'info'))
        self.assertFalse(any(p.is_dir() for p in (home/'.cache').iterdir()))
        self.assertNotIn('private diagnostic', output.getvalue())
        self.assertEqual(sum('chown' in args for args in calls), int(missing_proof_log or any(
            j == 'provenance' for j, _ in commands)))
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

        self.assertIn('Docker build exit=1', output)
        log, = self.cache.iterdir()
        self.assertIn(f'log={log}', output)
        self.assertEqual(log.stat().st_mode & 0o777, 0o600)
        self.assertEqual(log.read_bytes(), b'private diagnostic')

    def test_preparation_stages(self):
        for fail, message in [('info', 'Docker info could not start'), ('kvm', 'KVM preflight exit=3')]:
            status, commands, output = self.invoke('system24', fail=fail)
            self.assertEqual((status, commands), (1, []))
            self.assertIn(message, output)
            self.assertNotIn('Docker build', output)

    def test_build_start_and_log_errors(self):
        status, commands, output = self.invoke('static', fail='spawn')
        self.assertEqual((status, commands), (1, []))
        self.assertIn('Docker build could not start', output)
        self.assertNotIn('exit=', output)
        with patch.object(Path, 'rename', side_effect=OSError('private diagnostic')):
            status, commands, output = self.invoke('static', fail='build')
        self.assertEqual((status, commands), (1, []))
        self.assertIn('Docker build exit=1', output)
        self.assertIn('log unavailable', output)

    def test_cleanup_preserves_summary_and_retry(self):
        for cleanup, fail in (('', ''), ('chown', ''), ('spawn', ''), ('remove', ''),
                              ('chown remove', 'provenance'), ('chown', 'contracts')):
            with self.subTest(cleanup=cleanup, fail=fail):
                status, _, output = self.invoke('contracts', 'uninstall_standard_2', cleanup=cleanup, fail=fail)
                self.assertEqual(status, int(bool(cleanup)))
                summary = output.split('prepared=')[-1]
                for job in ('contracts', 'provenance', 'uninstall_standard_2'):
                    expected = 'FAIL' if job == fail else 'PASS'
                    if job.startswith('uninstall') and fail == 'provenance':
                        expected = 'BLOCKED'
                    self.assertIn(f'{expected} {job} ', summary)
                if 'chown' in cleanup or 'spawn' in cleanup:
                    self.assertIn('FAIL cleanup chown', output)
                if 'remove' in cleanup:
                    self.assertIn(f'FAIL cleanup directory {self.cache}/twpm-ci-', output)
                self.assertTrue(output.splitlines()[-1].startswith('FAIL ' if cleanup else 'PASS '))
                if fail:
                    retry = 'contracts' if fail == 'contracts' else 'uninstall_standard_2'
                    self.assertIn('Retry: python3 tools/ci.py ' + retry, output.splitlines())
                    self.assertIn('exit=1', output)
                else:
                    self.assertNotIn('Retry:', output)
                    self.assertFalse(list(self.cache.iterdir()))

    def test_live_contract_result_before_static_finishes(self):
        for fail in ('', 'contracts'):
            with self.subTest(fail=fail):
                live = ('FAIL contracts ', 'exit=1', 'log=') if fail else ('PASS contracts ',)
                status, commands, output = self.invoke('static', 'contracts', fail=fail, live=live)
                self.assertEqual(status, int(bool(fail)))
                self.assertCountEqual([j for j, _ in commands], ['contracts', 'static'])
                self.assertIn('PASS static ', output.split('prepared=')[-1])
                if not fail:
                    self.assertFalse(list(self.cache.iterdir()))
                    self.assertNotIn('Retry:', output)

    def test_live_blocking_and_late_failure_with_cleanup_error(self):
        consumers = [e['job'] for e in ENTRIES if e['path'] == 'tests/update_provenance.py']
        live = ['FAIL provenance ', *(f'BLOCKED {j} ' for j in consumers)]
        for late in (False, True):
            with self.subTest(late=late):
                fail = 'provenance static' if late else 'provenance'
                status, commands, output = self.invoke(*consumers, 'static', 'contracts', fail=fail,
                                                       cleanup='chown', live=live)
                self.assertEqual(status, 1)
                self.assertCountEqual([j for j, _ in commands], ['provenance', 'static', 'contracts'])
                self.assertIn('FAIL cleanup chown exit=42', output)
                summary = output.split('prepared=')[-1]
                for token in [*live, 'PASS contracts ', 'FAIL static ' if late else 'PASS static ']:
                    self.assertIn(token, summary)
                retry = consumers + (['static'] if late else [])
                self.assertEqual([line for line in output.splitlines() if line.startswith('Retry:')],
                                 ['Retry: python3 tools/ci.py ' + ' '.join(retry)])

    def check_saved(self, job, output):
        log, = self.cache.glob(f'*-{job}.log')
        self.assertIn(f'log={log}', output)
        self.assertEqual(log.stat().st_mode & 0o777, 0o600)
        self.assertEqual(log.read_bytes(), LOG_DATA)

    def test_job_log_failures_keep_queue_and_exit(self):
        for faults in [('create',), ('read',), ('partial',), ('read', 'rename'), ('chmod',),
                       ('rename',), ('close',), ('close', 'success'), ()]:
            with self.subTest(faults=faults), log_faults('contracts', *faults):
                success = 'success' in faults
                status, calls, output = self.invoke('static', 'contracts', 'regression', workers=1,
                                                     fail='' if success else 'contracts', code=24)
                self.assertEqual(status, 1)
                expected = ['static', 'regression'] if 'create' in faults else ['static', 'contracts', 'regression']
                self.assertEqual([j for j, _ in calls], expected)
                summary = output.split('prepared=')[1]
                for token in ('PASS static ', 'FAIL contracts ', 'PASS regression '):
                    self.assertIn(token, summary)
                self.assertIn('Retry: python3 tools/ci.py contracts', summary.splitlines())
                if 'create' in faults:
                    self.assertNotIn('exit=', output)
                    self.assertIn('log creation failed', output)
                    continue
                self.assertIn('exit=0' if success else 'exit=24', output)
                if 'close' in faults:
                    self.assertIn('log close failed', output)
                if 'read' in faults or 'partial' in faults:
                    self.assertIn('log read failed', output)
                    self.assertNotIn('tests/versions.sh', output)
                if 'partial' in faults:
                    self.assertIn('tests/preflight.sh', output)
                if not faults:
                    self.assertIn('at tests/versions.sh', output)
                if 'chmod' in faults or 'rename' in faults:
                    self.assertIn('log unavailable', output)
                    self.assertNotIn('log=', output)
                    self.assertFalse(list(self.cache.iterdir()))
                elif not success:
                    self.check_saved('contracts', output)

    def test_provenance_log_failure_blocks_consumers_only(self):
        consumers = [e['job'] for e in ENTRIES if e['path'] == ci.PROVENANCE]
        for fault in ('create', 'read', 'close'):
            with self.subTest(fault=fault), log_faults('provenance', fault):
                status, calls, output = self.invoke(*consumers, 'contracts', workers=1,
                                                     fail='provenance' if fault == 'read' else '',
                                                     code=37, missing_proof_log=fault == 'create')
                self.assertEqual(status, 1)
                self.assertEqual([j for j, _ in calls], ['contracts'] if fault == 'create'
                                 else ['provenance', 'contracts'])
                summary = output.split('prepared=')[1]
                self.assertIn('FAIL provenance ', summary)
                self.assertIn('PASS contracts ', summary)
                for job in consumers:
                    self.assertIn(f'BLOCKED {job} ', summary)
                self.assertIn('Retry: python3 tools/ci.py ' + ' '.join(consumers), summary.splitlines())
                if fault == 'read':
                    self.assertIn('exit=37', output)
                    self.check_saved('provenance', output)

    def test_consumer_log_failure_and_targeted_retry(self):
        first, second = 'uninstall_standard_2', 'uninstall_includes_2'
        with log_faults(first, 'create'):
            status, calls, output = self.invoke(first, second, workers=1)
        self.assertEqual(status, 1)
        self.assertEqual([j for j, _ in calls], ['provenance', second])
        self.assertIn('Retry: python3 tools/ci.py ' + first, output.splitlines())
        status, calls, output = self.invoke(first)
        self.assertEqual(status, 0)
        self.assertEqual([j for j, _ in calls], ['provenance', first])
        self.assertNotIn('PASS full', output)
        self.assertNotIn('Retry:', output)

    def test_unreadable_provenance_late_failure_and_cleanup(self):
        consumers = [e['job'] for e in ENTRIES if e['path'] == ci.PROVENANCE]
        live = ['FAIL provenance ', 'exit=37', 'log read failed', 'PASS contracts ',
                *(f'BLOCKED {j} ' for j in consumers)]
        with log_faults('provenance', 'read'):
            status, calls, output = self.invoke(*consumers, 'static', 'contracts', 'static',
                                                fail='provenance static', code=37, cleanup='chown', live=live)
        self.assertEqual(status, 1)
        self.assertCountEqual([j for j, _ in calls], ['provenance', 'contracts', 'static'])
        self.assertIn('FAIL cleanup chown exit=42', output)
        self.check_saved('provenance', output)
        summary = output.split('prepared=')[1]
        for token in ['FAIL provenance ', 'PASS contracts ', 'FAIL static ', *live[4:]]:
            self.assertIn(token, summary)
        self.assertEqual([line for line in output.splitlines() if line.startswith('Retry:')],
                         ['Retry: python3 tools/ci.py ' + ' '.join([*consumers, 'static'])])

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
