from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
import hashlib
import os
from pathlib import Path
import shutil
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

    @unittest.skipUnless(Path('/usr/bin/apt-get').exists() and shutil.which('gpg'),
                         'requires system APT and GnuPG')
    def test_real_apt_rejects_expired_indexes_and_corrupt_packages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            root.chmod(0o755)
            for directory in ('keys', 'lists/partial', 'archives/partial',
                              'repo/dists/stable/main/binary-amd64', 'repo/pool'):
                (root / directory).mkdir(parents=True)
            (root / 'keys').chmod(0o700)
            gpg = ['gpg', '--homedir', str(root / 'keys'), '--batch']
            subprocess.run(
                [*gpg, '--pinentry-mode', 'loopback', '--passphrase', '',
                 '--quick-generate-key', 'APT CI fixture <apt@example.invalid>', 'ed25519', 'sign', '1d'],
                check=True, capture_output=True, timeout=15,
            )
            keyring = root / 'fixture.gpg'
            keyring.write_bytes(subprocess.check_output([*gpg, '--export'], timeout=5))
            config = root / 'apt.conf'
            config.write_text('Dir::Etc::Parts "-"; Dir::Etc::main "-";\n'
                              'Dir::Cache::pkgcache ""; Dir::Cache::srcpkgcache "";\n')
            source = root / 'fixture.list'
            source.write_text(f'deb [arch=amd64 signed-by={keyring}] file:{root}/repo stable main\n')
            status = root / 'status'
            status.touch()
            package = 'pool/twpm-ci-apt-fixture.deb'
            (root / 'repo' / package).write_bytes(b'wrong')
            expected = hashlib.sha256(b'right').hexdigest()
            index = 'main/binary-amd64/Packages'
            dist = root / 'repo/dists/stable'
            packages = (
                'Package: twpm-ci-apt-fixture\nVersion: 1\nArchitecture: amd64\n'
                'Maintainer: CI Fixture <apt@example.invalid>\nDescription: APT negative fixture\n'
                f'Filename: {package}\nSize: 5\nSHA256: {expected}\n'
            ).encode()
            (dist / index).write_bytes(packages)
            for expired in (True, False):
                with self.subTest(expired=expired):
                    now = datetime.now(timezone.utc)
                    date = format_datetime(now - timedelta(days=2), usegmt=True)
                    valid = format_datetime(now + timedelta(days=(-1 if expired else 1)), usegmt=True)
                    release = dist / 'Release'
                    release.write_text(
                        'Suite: stable\nCodename: stable\nArchitectures: amd64\nComponents: main\n'
                        f'Date: {date}\nValid-Until: {valid}\nSHA256:\n'
                        f' {hashlib.sha256(packages).hexdigest()} {len(packages)} {index}\n'
                    )
                    subprocess.run([*gpg, '--yes', '--output', str(dist / 'InRelease'),
                                    '--clearsign', str(release)],
                                   check=True, capture_output=True, timeout=5)
                    result = subprocess.run(
                        ['bash', str(ROOT / 'tests/ci_apt.sh'), '/usr/bin/apt-get',
                         '-o', f'Dir::Etc::sourcelist={source}', '-o', 'Dir::Etc::sourceparts=-',
                         '-o', f'Dir::State::lists={root}/lists', '-o', f'Dir::State::status={status}',
                         '-o', f'Dir::Cache::archives={root}/archives', '--', 'twpm-ci-apt-fixture'],
                        env={**os.environ, 'LC_ALL': 'C', 'APT_CONFIG': str(config)},
                        capture_output=True, text=True, timeout=20,
                    )
                    self.assertEqual(result.returncode, 100, result.stdout + result.stderr)
                    self.assertIn('is expired' if expired else 'Hash Sum mismatch', result.stderr)
                    self.assertNotIn('APT local install:', result.stderr)
