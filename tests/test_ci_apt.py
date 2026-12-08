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
    def run_apt(self, failure='', status=100, message='', reserve_status=0, mirrorlist=False,
                main=None, expected_main=''):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            trace = path / 'trace'
            sources = path / 'sourceparts'
            sources.mkdir()
            main_file = path / 'sources.list'
            if main is not None:
                main_file.write_text(main)
            expected_main_file = path / 'expected-main'
            expected_main_file.write_text(expected_main)
            mirrors = path / 'apt-mirrors.txt'
            original_mirrors = ('http://primary.invalid/ubuntu/\tpriority:1\n'
                                'https://archive.ubuntu.com/ubuntu/\tpriority:2\n'
                                'https://security.ubuntu.com/ubuntu/\tpriority:3\n')
            original_mirrors += 'http://secondary.invalid/ubuntu/\tpriority:4\n'
            mirrors.write_text(original_mirrors)
            uri = f'mirror+file:{mirrors}' if mirrorlist else 'http://azure.archive.ubuntu.com/ubuntu/'
            original = (f'Types: deb\nURIs: {uri}\n'
                        'Suites: noble noble-updates noble-security\nComponents: main\n'
                        'Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg\n')
            stanza = ('Types: deb\nURIs: https://packages.example.invalid/ubuntu\n'
                      'Suites: noble\nComponents: main\n')
            (sources / 'ubuntu.sources').write_text(original + '\n' + stanza)
            for name, script in {
                'timeout': '''printf "timeout %s %s %s\\n" "$1" "$2" "$3" >> "$TRACE"
shift 3
case "$STATUS:$*" in
    124:*/primary/archives*" $FAILURE "*) exec /usr/bin/timeout -k 1s 0.2s "$@" ;;
esac
exec "$@"''',
                'apt-get': '''printf '%s\n' "$*" >> "$TRACE"
case "$*" in
    */reserve/sources*) reserve=yes ;;
    *) reserve=no ;;
esac
copied_main=
for arg do
    case "$arg" in
        Dir::Etc::sourcelist=*/reserve/sources.list) copied_main=${arg#*=} ;;
        Dir::Etc::sourceparts=*/reserve/sources)
            if [ "$MIRRORLIST" = 1 ]; then
                filtered=$(sed -n 's/^URIs: mirror+file://p' "${arg#*=}/ubuntu.sources" | sort -u)
                [ "$filtered" != "$MIRRORS" ] &&
                cmp -s "$filtered" "$FILTERED" || exit 98
            else
                grep -Fxq 'URIs: https://archive.ubuntu.com/ubuntu/' "${arg#*=}/ubuntu.sources" &&
                grep -Fxq 'URIs: https://security.ubuntu.com/ubuntu/' "${arg#*=}/ubuntu.sources" || exit 99
            fi
            grep -Fxq 'URIs: https://packages.example.invalid/ubuntu' "${arg#*=}/ubuntu.sources" &&
            grep -Fxq 'Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg' "${arg#*=}/ubuntu.sources" &&
            grep -Fxq 'Valid-Until-Max: 172800' "${arg#*=}/ubuntu.sources" &&
            grep -Fxq 'Valid-Until-Max: 259200' "${arg#*=}/ubuntu.sources" || exit 99 ;;
    esac
    if [ "$arg" = "$FAILURE" ]; then
        if [ "$reserve" = yes ]; then
            [ -n "$copied_main" ] && cmp -s "$copied_main" "$EXPECTED_MAIN" || exit 97
            if [ "$RESERVE_STATUS" -ne 0 ]; then printf '%s\n' "$MESSAGE" >&2; fi
            exit "$RESERVE_STATUS"
        fi
        printf '%s\n' "$MESSAGE" >&2
        if [ "$STATUS" = 124 ]; then
            exec sleep 5
        fi
        exit "$STATUS"
    fi
done
if [ "$reserve" = yes ]; then
    [ -n "$copied_main" ] && cmp -s "$copied_main" "$EXPECTED_MAIN" || exit 97
fi''',
            }.items():
                tool = path / name
                tool.write_text('#!/bin/sh\n' + script + '\n')
                tool.chmod(0o755)
            filtered = path / 'expected-mirrors'
            filtered.write_text(original_mirrors.split('\n', 1)[1])
            result = subprocess.run(
                ['bash', str(ROOT / 'tests/ci_apt.sh'), 'apt-get',
                 '-o', 'Acquire::https::CaInfo=/tmp/system-ca',
                 '-o', f'Dir::Etc::sourcelist={main_file}', '--',
                 '--no-install-recommends', 'conntrack', 'certbot'],
                env={**os.environ, 'PATH': f'{path}:{os.environ["PATH"]}',
                     'TRACE': str(trace), 'FAILURE': failure, 'STATUS': str(status),
                     'CI_APT_SOURCEPARTS': str(sources), 'MESSAGE': message,
                     'RESERVE_STATUS': str(reserve_status), 'TMPDIR': tmp,
                     'MIRRORS': str(mirrors), 'MIRRORLIST': str(int(mirrorlist)),
                     'FILTERED': str(filtered), 'EXPECTED_MAIN': str(expected_main_file)},
                capture_output=True, text=True, timeout=5,
            )
            self.assertEqual((sources / 'ubuntu.sources').read_text(), original + '\n' + stanza)
            self.assertEqual(mirrors.read_text(), original_mirrors)
            if main is None:
                self.assertFalse(main_file.exists())
            else:
                self.assertEqual(main_file.read_text(), main)
            self.assertFalse(list(path.glob('twpm-apt.*')))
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
        for phase, status, count in [('update', 100, 2), ('--download-only', 100, 4)]:
            with self.subTest(phase=phase, status=status):
                result, calls = self.run_apt(phase, status)
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertEqual(len(calls), count)
                self.assertFalse(any('--no-download' in call for call in calls))

    def test_network_failure_or_deadline_uses_one_clean_reserve(self):
        unavailable = ('Err:1 http://primary.invalid/index InRelease\n'
                       '  Unable to connect to primary.invalid:80:\n'
                       'E: Failed to fetch http://primary.invalid/index  Unable to connect to primary.invalid:80:\n'
                       'E: Some index files failed to download. They have been ignored, or old ones used instead.')
        for phase, status, message, attempts in (
            ('update', 100, unavailable, 7), ('--download-only', 124, '', 9),
        ):
            with self.subTest(phase=phase):
                result, calls = self.run_apt(phase, status, message)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(len(calls), attempts)
                self.assertIn('switching to reserve', result.stderr)
                self.assertIn('/reserve/lists', calls[-4])
                self.assertIn('/reserve/archives', calls[-2])
                self.assertIn('/reserve/archives', calls[-1])
                self.assertIn('--no-download install', calls[-1])

    def test_mirrorlist_deadline_excludes_only_observed_host(self):
        result, calls = self.run_apt(
            '--download-only', 124, 'Get:1 http://primary.invalid/ubuntu noble package',
            mirrorlist=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('excludes mirrorlist host primary.invalid', result.stderr)
        self.assertIn('--no-download install', calls[-1])

    def test_mirrorlist_without_observed_host_is_not_rewritten(self):
        result, calls = self.run_apt('--download-only', 124, mirrorlist=True)
        self.assertEqual(result.returncode, 124, result.stderr)
        self.assertEqual(len(calls), 4)
        self.assertNotIn('switching to reserve', result.stderr)

    def test_reserve_isolates_legacy_main_source(self):
        regional = 'deb [arch=amd64] http://us-west-2.ec2.archive.ubuntu.com/ubuntu/ noble main # ubuntu'
        canonical = regional.replace('http://us-west-2.ec2.archive.ubuntu.com', 'https://archive.ubuntu.com')
        foreign = 'deb [arch=amd64] https://packages.example.invalid/ubuntu noble main'
        for original, expected in ((None, ''), ('', ''), (regional+'\n', canonical+'\n'),
                                   (regional+'\n'+foreign+'\n', canonical+'\n'+foreign+'\n')):
            with self.subTest(original=original):
                failure = 'E: Failed to fetch http://primary.invalid/index  Connection timed out'
                result, calls = self.run_apt('update', 100, failure, main=original, expected_main=expected)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('/reserve/sources.list', calls[-4])
                self.assertIn('/reserve/sources.list', calls[-1])

    def test_ambiguous_mirrorlist_reports_only_candidate_hosts(self):
        message = ('Get:1 http://primary.invalid/ubuntu/path noble package\n'
                   'Get:2 http://secondary.invalid/ubuntu/other noble package')
        result, calls = self.run_apt('--download-only', 124, message, mirrorlist=True)
        self.assertEqual(result.returncode, 124, result.stderr)
        self.assertEqual(len(calls), 4)
        self.assertIn('ambiguous mirrorlist hosts: primary.invalid, secondary.invalid', result.stderr)
        self.assertNotIn('/ubuntu/', result.stderr)
        self.assertNotIn('switching to reserve', result.stderr)

    def test_fatal_diagnostics_prevent_fallback_even_with_transport_error(self):
        network = 'E: Failed to fetch http://primary.invalid/index  Connection timed out\n'
        for diagnostic in (
            "W: GPG error: http://primary.invalid noble InRelease: The following signatures couldn't be verified: NO_PUBKEY 0123456789ABCDEF",
            "E: The repository 'http://primary.invalid noble InRelease' is not signed.",
            'E: Failed to fetch http://primary.invalid/pool/pkg.deb  Hash Sum mismatch',
            'E: Failed to fetch http://primary.invalid/index  Could not handshake: Error in the certificate verification.',
            'Error: Unexpected APT diagnostic',
        ):
            with self.subTest(diagnostic=diagnostic):
                result, calls = self.run_apt('update', 100, network + diagnostic)
                self.assertEqual(result.returncode, 100, result.stderr)
                self.assertEqual(len(calls), 2)
                self.assertNotIn('switching to reserve', result.stderr)

    def test_reserve_failure_stops_before_install(self):
        error = 'E: Failed to fetch http://primary.invalid/index  Temporary failure resolving host'
        result, calls = self.run_apt('update', 100, error, reserve_status=100)
        self.assertEqual(result.returncode, 100, result.stderr)
        self.assertEqual(len(calls), 4)
        self.assertIn('reserve index update failed', result.stderr)

    def test_integrity_failure_never_switches_even_at_deadline(self):
        error = ('E: Failed to fetch http://primary.invalid/index  Connection timed out\n'
                 'E: Failed to fetch http://primary.invalid/package  Hash Sum mismatch')
        result, calls = self.run_apt('--download-only', 124, error)
        self.assertEqual(result.returncode, 124, result.stderr)
        self.assertEqual(len(calls), 4)
        self.assertNotIn('switching to reserve', result.stderr)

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
            self.assertIn('is not signed', result.stdout)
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
                    self.assertIn('is expired' if expired else 'Hash Sum mismatch', result.stdout)
                    self.assertNotIn('APT local install:', result.stderr)
