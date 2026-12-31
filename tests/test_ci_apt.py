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
                main=None, expected_main='', deb822_limit=None, expected_ages=('172800', '259200'), image_mirrors=None):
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
            if image_mirrors is not None:
                original = (original.replace(uri, 'http://archive.ubuntu.com/ubuntu/')
                            .replace('noble noble-updates noble-security', 'noble noble-updates') +
                            '\n' + original.replace(uri, 'http://security.ubuntu.com/ubuntu/')
                            .replace('noble noble-updates noble-security', 'noble-security'))
            stanza = ('Types: deb\nURIs: https://packages.example.invalid/ubuntu\n'
                      'Suites: noble\nComponents: main\n')
            source_data = original + (f'Valid-Until-Max: {deb822_limit}\n'
                                      if deb822_limit is not None else '') + '\n' + stanza
            (sources / 'ubuntu.sources').write_text(source_data)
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
        Dir::Etc::sourceparts=*/image-sources)
            if [ "$IMAGE_MIRRORS" = absent ]; then
                grep '^URIs:' "${arg#*=}/ubuntu.sources" >> "$TRACE"
            elif [ "$IMAGE_MIRRORS" = present ] && [ "$reserve" = no ]; then
                sed -n 's/^URIs: mirror+file://p' "${arg#*=}/ubuntu.sources" | sort -u |
                    while IFS= read -r file; do cat "$file"; done >> "$TRACE"
            fi ;;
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
            actual=$(awk '/^Suites: / {suite=$2} /^Valid-Until-Max: / && (suite == "noble-updates" || suite == "noble-security") {print suite "=" $2}' "${arg#*=}/ubuntu.sources" | paste -sd ',' -)
            if [ "$actual" != "noble-updates=$EXPECTED_UPDATES,noble-security=$EXPECTED_SECURITY" ]; then
                printf 'Deb822 actual %s; expected security=%s updates=%s\n' "$actual" "$EXPECTED_SECURITY" "$EXPECTED_UPDATES" >&2
                exit 99
            fi ;;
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
            args = ['apt-get',
                 '-o', 'Acquire::https::CaInfo=/tmp/system-ca',
                 '-o', f'Dir::Etc::sourcelist={main_file}', '--',
                 '--no-install-recommends', 'conntrack', 'certbot']
            if image_mirrors is not None:
                secret = path / 'secret'
                if image_mirrors != 'absent':
                    secret.write_text(image_mirrors)
                args = ['--image', '--mirrorlist', str(secret), 'conntrack', 'certbot']
            config = path / 'apt.conf'
            config.write_text(f'Dir::Etc::sourcelist "{main_file}";\n')
            result = subprocess.run(
                ['bash', str(ROOT / 'tests/ci_apt.sh'), *args],
                env={**os.environ, 'PATH': f'{path}:{os.environ["PATH"]}',
                     'TRACE': str(trace), 'FAILURE': failure, 'STATUS': str(status),
                     'APT_CONFIG': str(config),
                     'IMAGE_MIRRORS': 'absent' if image_mirrors == 'absent' else 'present',
                     'CI_APT_SOURCEPARTS': str(sources), 'MESSAGE': message,
                     'RESERVE_STATUS': str(reserve_status), 'TMPDIR': tmp,
                     'MIRRORS': str(mirrors), 'MIRRORLIST': str(int(mirrorlist)),
                     'FILTERED': str(filtered), 'EXPECTED_MAIN': str(expected_main_file),
                     'EXPECTED_SECURITY': expected_ages[0], 'EXPECTED_UPDATES': expected_ages[1]},
                capture_output=True, text=True, timeout=5,
            )
            self.assertEqual((sources / 'ubuntu.sources').read_text(), source_data)
            self.assertEqual(mirrors.read_text(), original_mirrors)
            if main is None:
                self.assertFalse(main_file.exists())
            else:
                self.assertEqual(main_file.read_text(), main)
            self.assertFalse(list(path.glob('twpm-apt.*')))
            return result, trace.read_text().splitlines() if trace.exists() else []

    def test_image_regional_primary_and_canonical_reserve(self):
        regional = 'http://azure.archive.ubuntu.com/ubuntu/'
        mirrorlist = (f'{regional}\tpriority:1\n'
                      'https://archive.ubuntu.com/ubuntu/\tpriority:2\n'
                      'https://security.ubuntu.com/ubuntu/\tpriority:3\n')
        network_error = (f'Err:2 {regional} noble InRelease\n'
                         '  Could not connect to azure.archive.ubuntu.com:80\n'
                         'E: Failed to fetch mirror+file:/tmp/fixture/dists/noble/InRelease  '
                         'Could not connect to azure.archive.ubuntu.com:80')
        for phase, code, message, reserve_code in (
            ('', 100, '', 0), ('update', 100, network_error, 0),
            ('--download-only', 124, f'Get:2 {regional} noble/main package', 0),
            ('update', 100, network_error, 100),
        ):
            with self.subTest(phase=phase, code=code, reserve_code=reserve_code):
                result, trace = self.run_apt(phase, code, message, reserve_status=reserve_code,
                                             image_mirrors=mirrorlist)
                self.assertEqual(result.returncode, reserve_code, result.stdout + result.stderr)
                self.assertIn(f'{regional}\tpriority:1', trace)
                self.assertNotIn('https://archive.ubuntu.com/ubuntu/\tpriority:2', trace)
                if phase:
                    self.assertIn('excludes mirrorlist host azure.archive.ubuntu.com', result.stderr)
                    self.assertTrue(any('/reserve/lists' in line and ' update' in line for line in trace))
                if reserve_code:
                    self.assertFalse(any('--no-download' in line for line in trace))
                else:
                    self.assertTrue(any('--no-download install' in line for line in trace))
                    if phase:
                        self.assertTrue(any('/reserve/archives' in line and '--download-only' in line
                                            for line in trace))
                        self.assertIn('/reserve/archives', trace[-1])

    def test_image_integrity_errors_cannot_trigger_reserve(self):
        mirrorlist = 'http://azure.archive.ubuntu.com/ubuntu/\tpriority:1\n'
        regional_error = ('Err:1 http://azure.archive.ubuntu.com/ubuntu noble-security InRelease\n'
                          '  Could not connect to azure.archive.ubuntu.com:80\n')
        for error in ('E: The repository is not signed.',
                      'E: Release file is expired.',
                      'E: Failed to fetch mirror+file:/fixture/pkg.deb  Hash Sum mismatch'):
            with self.subTest(error=error):
                result, trace = self.run_apt('update', 100, regional_error + error,
                                             image_mirrors=mirrorlist)
                self.assertEqual(result.returncode, 100, result.stderr)
                self.assertNotIn('switching to reserve', result.stderr)
                self.assertFalse(any('/reserve/' in line or '--no-download' in line for line in trace))

    def test_image_rejects_invalid_mirrorlist(self):
        for mirrorlist in ('', 'http://mirror.example.invalid/ubuntu/\tpriority:1\n',
                           'http://azure.archive.ubuntu.com/ubuntu/\ttype:deb\n',
                           'https://archive.ubuntu.com/ubuntu/\tpriority:2\n',
                           'http://azure.archive.ubuntu.com/ubuntu/\tpriority:1\n'
                           'http://us-east-2.ec2.archive.ubuntu.com/ubuntu/\tpriority:1\n'):
            with self.subTest(mirrorlist=mirrorlist):
                result, trace = self.run_apt(image_mirrors=mirrorlist)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('APT image mirrorlist rejected', result.stderr)
                self.assertEqual(trace, [])

    def test_image_without_mirrorlist_preserves_https_sources_and_ca(self):
        result, trace = self.run_apt(image_mirrors='absent')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('APT image regional mirrorlist unavailable', result.stderr)
        self.assertNotIn('switching to reserve', result.stderr)
        expected_sources = {
            'URIs: https://archive.ubuntu.com/ubuntu/',
            'URIs: https://security.ubuntu.com/ubuntu/',
            'URIs: https://packages.example.invalid/ubuntu',
        }
        self.assertEqual({line for line in trace if line.startswith('URIs:')}, expected_sources)
        calls = [line for line in trace if line.startswith('-o ')]
        self.assertEqual(len(calls), 3)
        self.assertTrue(all('Acquire::https::CaInfo=/run/secrets/system-ca.pem' in call
                            and '/primary/' in call for call in calls))
        self.assertIn(' update', calls[0])
        self.assertIn('--download-only install', calls[1])
        self.assertIn('--no-download install', calls[2])

    def test_image_deadline_without_distinct_confirmed_reserve(self):
        for mirrorlist in ('absent', 'http://azure.archive.ubuntu.com/ubuntu/\tpriority:1\n'):
            with self.subTest(mirrorlist=mirrorlist):
                result, trace = self.run_apt('--download-only', 124, image_mirrors=mirrorlist)
                self.assertEqual(result.returncode, 124, result.stdout + result.stderr)
                self.assertIn('APT has no confirmed distinct reserve', result.stderr)
                self.assertFalse(any('/reserve/' in line or '--no-download' in line for line in trace))

    def test_verified_download_precedes_local_install(self):
        result, calls = self.run_apt()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(calls), 5)
        self.assertIn('APT::Update::Error-Mode=any update', calls[1])
        for call in (calls[1], calls[3]):
            self.assertIn('Acquire::Languages=none', call)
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

    def test_legacy_reserve_caps_security_and_updates(self):
        regional = 'http://us-west-2.ec2.archive.ubuntu.com/ubuntu/'
        security = f'deb {regional} noble-security main'
        updates = (f'deb [arch=amd64 signed-by=/fixture.gpg valid-until-max=90000] '
                   f'{regional} noble-updates universe')
        canonical = 'deb https://archive.ubuntu.com/ubuntu/ noble-updates main'
        canonical_security = 'deb https://archive.ubuntu.com/ubuntu/ noble-security main'
        third_party = 'deb [valid-until-max=400000] https://packages.example.invalid/ubuntu noble-security main'
        bounded_security = ('deb [check-valid-until=yes valid-until-max=172800] '
                            'https://security.ubuntu.com/ubuntu/ noble-security main')
        bounded_updates = ('deb [arch=amd64 signed-by=/fixture.gpg valid-until-max=90000 check-valid-until=yes] '
                           'https://archive.ubuntu.com/ubuntu/ noble-updates universe')
        bounded_canonical = ('deb [check-valid-until=yes valid-until-max=259200] '
                             'https://archive.ubuntu.com/ubuntu/ noble-updates main')
        bounded_canonical_security = ('deb [check-valid-until=yes valid-until-max=172800] '
                                      'https://archive.ubuntu.com/ubuntu/ noble-security main')
        for primary, reserve in (
            ([canonical_security, security], [bounded_canonical_security, bounded_security]),
            ([security], [bounded_security]),
            ([canonical], [bounded_canonical]),
            ([third_party], [third_party]),
            ([security, updates, third_party], [bounded_security, bounded_updates, third_party]),
        ):
            with self.subTest(primary=primary):
                failure = 'E: Failed to fetch http://primary.invalid/index  Connection timed out'
                result, _ = self.run_apt('update', 100, failure, main='\n'.join(primary)+'\n',
                                         expected_main='\n'.join(reserve)+'\n')
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_deb822_reserve_age_numeric_comparison(self):
        for value, security, updates in (
            ('90000', '90000', '90000'),
            ('1000000', '172800', '259200'),
            (None, '172800', '259200'),
            ('0', '172800', '259200'),
        ):
            with self.subTest(value=value):
                error = 'E: Failed to fetch http://primary.invalid/index  Connection timed out'
                result, _ = self.run_apt('update', 100, error, deb822_limit=value,
                                         expected_ages=(security, updates))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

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
    def test_real_apt_enforces_expiry_age_and_package_hashes(self):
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
            parts = root / 'parts'
            parts.mkdir()
            other = root / 'other/dists/stable'
            (other / index).parent.mkdir(parents=True)
            (other / index).write_bytes(packages)
            (root / 'other/pool').symlink_to(root / 'repo/pool')
            cases = (
                (48, -1, None, 'is expired'),
                (48, 1, None, 'Hash Sum mismatch'),
                (60, None, None, 'Hash Sum mismatch'),
                (60, None, 172800, 'is expired'),
                (60, None, 259200, 'Hash Sum mismatch'),
                (84, None, 259200, 'is expired'),
            )
            for hours, valid_days, max_age, diagnostic in cases:
                with self.subTest(hours=hours, valid_days=valid_days, max_age=max_age):
                    options = f'arch=amd64 signed-by={keyring}'
                    if max_age:
                        options += f' check-valid-until=yes valid-until-max={max_age}'
                    source.write_text(f'deb [{options}] file:{root}/repo stable main\n')
                    now = datetime.now(timezone.utc)
                    date = format_datetime(now - timedelta(hours=hours), usegmt=True)
                    valid = ''
                    if valid_days is not None:
                        valid = 'Valid-Until: ' + format_datetime(now + timedelta(days=valid_days), usegmt=True) + '\n'
                    release = dist / 'Release'
                    release.write_text(
                        'Suite: stable\nCodename: stable\nArchitectures: amd64\nComponents: main\n'
                        f'Date: {date}\n{valid}SHA256:\n'
                        f' {hashlib.sha256(packages).hexdigest()} {len(packages)} {index}\n'
                    )
                    subprocess.run([*gpg, '--yes', '--output', str(dist / 'InRelease'),
                                    '--clearsign', str(release)],
                                   check=True, capture_output=True, timeout=5)
                    if hours == 60:
                        fresh = other / 'Release'
                        fresh.write_text(release.read_text().replace(date, format_datetime(now, usegmt=True)))
                        subprocess.run([*gpg, '--yes', '--output', str(other / 'InRelease'),
                                        '--clearsign', str(fresh)],
                                       check=True, capture_output=True, timeout=5)
                        (parts / 'other.sources').write_text(
                            f'Types: deb\nURIs: file:{root}/other\nSuites: stable\n'
                            f'Components: main\nSigned-By: {keyring}\nValid-Until-Max: 172800\n'
                        )
                    result = subprocess.run(
                        ['bash', str(ROOT / 'tests/ci_apt.sh'), '/usr/bin/apt-get',
                         '-o', f'Dir::Etc::sourcelist={source}',
                         '-o', f'Dir::Etc::sourceparts={parts if hours == 60 else "-"}',
                         '-o', f'Dir::State::lists={root}/lists', '-o', f'Dir::State::status={status}',
                         '-o', f'Dir::Cache::archives={root}/archives', '--', 'twpm-ci-apt-fixture'],
                        env={**os.environ, 'LC_ALL': 'C', 'APT_CONFIG': str(config)},
                        capture_output=True, text=True, timeout=20,
                    )
                    self.assertEqual(result.returncode, 100, result.stdout + result.stderr)
                    self.assertIn(diagnostic, result.stdout)
                    self.assertNotIn('APT local install:', result.stderr)
