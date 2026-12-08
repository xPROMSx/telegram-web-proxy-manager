import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class AptTests(unittest.TestCase):
    def run_apt(self, failure='', status=100):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            trace = path / 'trace'
            for name, script in {
                'timeout': 'printf "timeout %s %s %s\\n" "$1" "$2" "$3" >> "$TRACE"\nshift 3\nexec "$@"',
                'apt-get': '''printf '%s\n' "$*" >> "$TRACE"
for arg do
    if [ "$arg" = "$FAILURE" ]; then exit "$STATUS"; fi
done''',
            }.items():
                tool = path / name
                tool.write_text('#!/bin/sh\n' + script + '\n')
                tool.chmod(0o755)
            result = subprocess.run(
                ['bash', str(ROOT / 'tests/ci_apt.sh'), 'apt-get',
                 '-o', 'Acquire::https::CaInfo=/tmp/system-ca', '--',
                 '--no-install-recommends', 'conntrack', 'certbot'],
                env={**os.environ, 'PATH': f'{path}:{os.environ["PATH"]}',
                     'TRACE': str(trace), 'FAILURE': failure, 'STATUS': str(status)},
                capture_output=True, text=True, timeout=5,
            )
            return result, trace.read_text().splitlines() if trace.exists() else []

    def test_verified_download_precedes_local_install(self):
        result, calls = self.run_apt()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(calls), 5)
        self.assertIn('APT::Update::Error-Mode=any update', calls[1])
        for call in (calls[1], calls[3]):
            self.assertIn('Acquire::Retries=1', call)
            self.assertIn('Acquire::http::Timeout=15', call)
            self.assertIn('Acquire::https::Timeout=15', call)
            self.assertNotIn('AllowInsecure', call)
        self.assertIn('Acquire::https::CaInfo=/tmp/system-ca', calls[3])
        self.assertIn('--download-only install -y --no-install-recommends conntrack certbot', calls[3])
        self.assertIn('--no-download install -y --no-install-recommends conntrack certbot', calls[4])
        self.assertNotIn('timeout', calls[4])

    def test_failed_update_or_fetch_prevents_install(self):
        for phase, status, count in [('update', 100, 2), ('--download-only', 100, 4),
                                      ('--download-only', 124, 4)]:
            with self.subTest(phase=phase, status=status):
                result, calls = self.run_apt(phase, status)
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertEqual(len(calls), count)
                self.assertFalse(any('--no-download' in call for call in calls))

    @unittest.skipUnless(Path('/usr/bin/apt-get').exists(), 'requires system APT')
    def test_real_apt_rejects_unsigned_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            root.chmod(0o755)
            (root / 'repo/dists/stable').mkdir(parents=True)
            (root / 'repo/dists/stable/Release').write_text('Suite: stable\nCodename: stable\n')
            (root / 'lists/partial').mkdir(parents=True)
            config = root / 'apt.conf'
            config.write_text('Dir::Etc::Parts "-"; Dir::Etc::main "-";\n'
                              'Dir::Cache::pkgcache ""; Dir::Cache::srcpkgcache "";\n')
            source = root / 'fixture.list'
            source.write_text(f'deb file:{root}/repo stable main\n')
            result = subprocess.run(
                ['bash', str(ROOT / 'tests/ci_apt.sh'), '/usr/bin/apt-get',
                 '-o', f'Dir::Etc::sourcelist={source}', '-o', 'Dir::Etc::sourceparts=-',
                 '-o', f'Dir::State::lists={root}/lists', '-o', 'APT::Get::List-Cleanup=false',
                 '--', 'conntrack'],
                env={**os.environ, 'LC_ALL': 'C', 'APT_CONFIG': str(config)},
                capture_output=True, text=True, timeout=15,
            )
            self.assertEqual(result.returncode, 100, result.stdout + result.stderr)
            self.assertIn('is not signed', result.stderr)
            self.assertNotIn('APT package download:', result.stderr)
