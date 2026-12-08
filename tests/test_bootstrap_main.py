"""Real isolated bootstrap install, with only HTTPS transport replaced by fixtures."""
import hashlib
import json
import os
import py_compile
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SHA = 'a' * 40
REPO = 'xPROMSx/telegram-web-proxy-manager'
ASSETS = ('SHA256SUMS', 'telemt-web-manager.sh', 'safety.py')


@unittest.skipUnless(os.geteuid() == 0, 'root-owned installation fixture')
class MainInstall(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='main-bootstrap-', dir='/var/tmp')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for name in ('opt', 'bin', 'lock', 'fixtures'):
            (self.root / name).mkdir(0o700)
        self.fixtures = self.root / 'fixtures'
        self.write_json('repository', dict(id=1398514078,
            full_name=REPO, name='telegram-web-proxy-manager', html_url='https://github.com/'+REPO,
            owner=dict(id=102687702, login='xPROMSx'), private=False, fork=False, archived=False, disabled=False))
        self.candidate('1.3.6')

    def write_json(self, name, data):
        (self.fixtures / name).write_text(json.dumps(data))

    def candidate(self, version, *, tag=None, legacy=False, annotated=False):
        tag = tag or 'v' + version
        marker = self.root / 'executed'
        for name, src, field, value, action in (
                ('telemt-web-manager.sh', 'telemt-web-manager.sh', 'readonly SCRIPT_VERSION', version,
                 f'touch "{marker}"'),
                ('safety.py', 'lib/safety.py', 'UPDATE_MANAGER_VERSION ', f" '{version}'",
                 f'open({str(marker)!r}, "w").write("executed")')):
            text, count = re.subn(rf'^{field}=.*$', f'{field}={value}', (ROOT / src).read_text(), flags=re.M)
            self.assertEqual(count, 1)
            (self.fixtures / name).write_text(text + '\n' + action + '\n')
        self.write_checksums()
        assets = []
        if not legacy:
            for index, name in enumerate(ASSETS, start=1):
                data = (self.fixtures / name).read_bytes()
                assets.append(dict(id=index, name=name, size=len(data),
                    digest='sha256:' + hashlib.sha256(data).hexdigest(),
                    browser_download_url=f'https://github.com/{REPO}/releases/download/{tag}/{name}'))
        self.release = dict(id=1, url=f'https://api.github.com/repos/{REPO}/releases/1', tag_name=tag,
                            draft=False, prerelease='-' in tag, published_at='2026-10-01T00:00:00Z',
                            html_url=f'https://github.com/{REPO}/releases/tag/{tag}', assets=assets)
        self.write_json('release', self.release)
        self.write_json('tag', dict(ref='refs/tags/' + tag,
            object=dict(type='tag' if annotated else 'commit', sha='b' * 40 if annotated else SHA)))
        self.write_json('annotated', dict(sha='b' * 40, object=dict(type='commit', sha=SHA)))

    def write_checksums(self):
        (self.fixtures / 'SHA256SUMS').write_text(''.join(
            f'{hashlib.sha256((self.fixtures / name).read_bytes()).hexdigest()}  {name}\n'
            for name in ASSETS[1:]))

    def run_install(self, success=True, *args):
        (self.root / 'requests').write_text('')
        script = r'''source "$1"
INSTALL_DIR=$2/opt/manager; LAUNCHER=$2/bin/telemt-web-manager
BOOTSTRAP_LOCK=$2/lock/manager; MANAGER_STATE=$2/state; MANAGER_SYSTEMD_ROOT=$2/systemd
FIXTURE=$2/fixtures; REQUESTS=$2/requests
bootstrap_repository_metadata() { cp "$FIXTURE/repository" "$2"; printf 200; }
curl() {
    local url=${@: -3:1} target=${@: -1} name
    [[ $* == *"--proto =https --proto-redir =https --tlsv1.2"* ]] || exit 88
    printf '%s\n' "$url" >>"$REQUESTS"
    case $url in
        https://api.github.com/repos/"$MANAGER_REPO"/releases/latest|https://api.github.com/repos/"$MANAGER_REPO"/releases/tags/*)
            if [[ -f $FIXTURE/api-failure ]]; then return "$(cat "$FIXTURE/api-failure")"; fi
            name=release;;
        https://api.github.com/repos/"$MANAGER_REPO"/git/ref/tags/*) name=tag;;
        https://api.github.com/repos/"$MANAGER_REPO"/git/tags/bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb) name=annotated;;
        https://github.com/"$MANAGER_REPO"/releases/download/*) name=${url##*/};;
        https://raw.githubusercontent.com/"$MANAGER_REPO"/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/telemt-web-manager.sh) name=telemt-web-manager.sh;;
        https://raw.githubusercontent.com/"$MANAGER_REPO"/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/lib/safety.py) name=safety.py;;
        *) return 1;;
    esac
    cp "$FIXTURE/$name" "$target"
}
shift 2; bootstrap_main --no-start "$@"
'''
        result = subprocess.run(['bash', '-c', script, 'fixture', str(ROOT / 'install.sh'), str(self.root), *args],
                                capture_output=True, timeout=20)
        self.assertEqual(result.returncode == 0, success, result.stderr.decode())
        self.assertFalse((self.root / 'executed').exists(), 'candidate executed')
        if success:
            self.assertEqual((self.root / 'opt/manager/telemt-web-manager.sh').read_bytes(),
                             (self.fixtures / 'telemt-web-manager.sh').read_bytes())
            self.assertEqual((self.root / 'opt/manager/lib/safety.py').read_bytes(),
                             (self.fixtures / 'safety.py').read_bytes())
        return result

    def snapshot(self):
        return {str(p.relative_to(self.root)): (p.read_bytes() if p.is_file() else None,
                    p.stat().st_mode, p.stat().st_uid, p.stat().st_gid, p.stat().st_ino)
                for name in ('opt', 'bin') for p in (self.root / name).rglob('*')}

    def requests(self):
        return (self.root / 'requests').read_text().splitlines()

    def assert_unchanged(self, before, *args):
        result = self.run_install(False, *args)
        self.assertEqual(before, self.snapshot())
        self.assertFalse(any('raw.githubusercontent.com' in url or '/heads/' in url for url in self.requests()))
        return result

    def test_latest_and_exact_assets_succeed(self):
        for endpoint, args in (('latest', ()), ('tags/v1.3.6', ('--version', 'v1.3.6'))):
            result = self.run_install(True, *args)
            self.assertIn(b'Installed manager 1.3.6', result.stdout)
            self.assertIn(SHA.encode(), result.stdout)
            self.assertEqual(self.requests(), [
                f'https://api.github.com/repos/{REPO}/releases/{endpoint}',
                f'https://api.github.com/repos/{REPO}/git/ref/tags/v1.3.6',
                *(f'https://github.com/{REPO}/releases/download/v1.3.6/{name}' for name in ASSETS)])

    def test_latest_api_failures_and_bad_metadata_never_fall_back(self):
        self.run_install()
        before = self.snapshot()
        latest = [f'https://api.github.com/repos/{REPO}/releases/latest']
        for failure in ('404', '403', '429', '28'):
            with self.subTest(failure=failure):
                (self.fixtures / 'api-failure').write_text(failure)
                self.assert_unchanged(before)
                self.assertEqual(self.requests(), latest)
        (self.fixtures / 'api-failure').unlink()
        (self.fixtures / 'release').write_text('{bad json')
        self.assert_unchanged(before)
        self.assertEqual(self.requests(), latest)
        for field, value in (('id', 0), ('id', True), ('url', 'https://example.invalid'),
                             ('html_url', 'https://example.invalid'), ('tag_name', 'v01.3.6'),
                             ('draft', True), ('prerelease', True), ('prerelease', 0),
                             ('published_at', None), ('published_at', 'bad-date')):
            with self.subTest(field=field, value=value):
                self.write_json('release', self.release | {field: value})
                self.assert_unchanged(before)
                self.assertEqual(self.requests(), latest)
        for tag in ('v1.3.5-rc.1', 'v1.3.5+build'):
            self.candidate(tag[1:])
            self.assert_unchanged(before)
            self.assertEqual(self.requests(), latest)

    def test_historical_assetless_only_with_exact_tag(self):
        self.candidate('1.3.5', legacy=True)
        self.assert_unchanged({})
        self.run_install(True, '--version', 'v1.3.5')
        self.assertEqual(self.requests()[-2:], [
            f'https://raw.githubusercontent.com/{REPO}/{SHA}/telemt-web-manager.sh',
            f'https://raw.githubusercontent.com/{REPO}/{SHA}/lib/safety.py'])
        self.candidate('1.3.6')
        self.run_install()
        before = self.snapshot()
        for tag in ('v1.3.6', 'v1.3.10', 'v2.0.0'):
            with self.subTest(tag=tag):
                self.candidate(tag[1:], legacy=True)
                self.assert_unchanged(before, '--version', tag)
        self.candidate('1.3.5', legacy=True)
        self.assert_unchanged(before)
        self.run_install(True, '--version', 'v1.3.5')

    def test_historical_prerelease_annotated_tag_and_pair_version(self):
        tag = 'v1.2.3-alpha.10'
        self.candidate(tag[1:], legacy=True, annotated=True)
        self.run_install(True, '--version', tag)
        self.assertIn(f'https://api.github.com/repos/{REPO}/git/tags/' + 'b' * 40, self.requests())
        before = self.snapshot()
        self.candidate('1.1.0', tag='v1.1.1', legacy=True)
        result = self.run_install(False, '--version', 'v1.1.1')
        self.assertIn(b'Manager pair version 1.1.0 does not match release tag v1.1.1', result.stderr)
        self.assertEqual(self.snapshot(), before)
        self.candidate('1.3.7', tag='v1.3.6')
        result = self.assert_unchanged(before, '--version', 'v1.3.6')
        self.assertIn(b'Manager pair version 1.3.7 does not match release tag v1.3.6', result.stderr)

    def test_invalid_assets_never_fall_back(self):
        self.run_install()
        before = self.snapshot()
        for version in ('1.3.5', '1.3.6'):
            self.candidate(version)
            assets = self.release['assets']
            for invalid in (assets[:-1], assets + [assets[0]], [assets[0], assets[0], assets[2]],
                            [assets[0] | {'name': 'unexpected'}, *assets[1:]]):
                with self.subTest(version=version, invalid=invalid):
                    self.write_json('release', self.release | {'assets': invalid})
                    self.assert_unchanged(before, '--version', 'v' + version)
        self.candidate('1.3.6')
        assets = self.release['assets']
        for field, value in (('id', assets[1]['id']), ('id', -1), ('id', True), ('size', 0),
                             ('size', 8388609), ('size', '100'), ('size', assets[0]['size'] + 1),
                             ('digest', 'sha512:' + 'a'*64), ('digest', 'sha256:' + 'a'*64),
                             ('browser_download_url', 'http://github.com/' + REPO),
                             ('browser_download_url', 'https://example.invalid/foreign')):
            with self.subTest(field=field, value=value):
                self.write_json('release', self.release | {'assets': [assets[0] | {field: value}, *assets[1:]]})
                self.assert_unchanged(before)
        self.write_json('release', self.release | {'assets': [{**a, 'digest': None} for a in assets]})
        self.run_install()

    def test_invalid_checksums_pair_and_downloads_preserve_installation(self):
        self.run_install()
        before = self.snapshot()
        for name, content in (('SHA256SUMS', None), ('telemt-web-manager.sh', None), ('safety.py', None),
                              ('telemt-web-manager.sh', b''), ('safety.py', b'')):
            with self.subTest(name=name, content=content):
                self.candidate('1.3.6')
                if content is None: (self.fixtures / name).unlink()
                else: (self.fixtures / name).write_bytes(content)
                self.assert_unchanged(before)
        for mode in ('wrong-hash', 'duplicate', 'path', 'third-record', 'only-one', 'bad-digest'):
            with self.subTest(mode=mode):
                self.candidate('1.3.6')
                sums = self.fixtures / 'SHA256SUMS'
                first, second = sums.read_text().splitlines(keepends=True)
                sums.write_text({
                    'wrong-hash': '0' * 64 + first[64:] + second,
                    'duplicate': first + first,
                    'path': first + second.replace('safety.py', '../safety.py'),
                    'third-record': first + second + first,
                    'only-one': first,
                    'bad-digest': 'g' + first[1:] + second,
                }[mode])
                assets = self.release['assets']
                self.write_json('release', self.release | {'assets': [
                    assets[0] | {'size': sums.stat().st_size, 'digest': None}, *assets[1:]]})
                self.assert_unchanged(before)
        for name, suffix in (('telemt-web-manager.sh', '\nif then\n'), ('safety.py', '\nif :\n'),
                             ('safety.py', "\nUPDATE_MANAGER_VERSION = '99.0.0'\n"),
                             ('safety.py', '\nUPDATE_MANAGER_VERSION = str(99)\n')):
            with self.subTest(name=name, suffix=suffix):
                self.candidate('1.3.6')
                path = self.fixtures / name
                path.write_text(path.read_text() + suffix)
                self.write_checksums()
                self.write_json('release', self.release | {'assets': [
                    asset | {'size': (self.fixtures / asset['name']).stat().st_size, 'digest': None}
                    for asset in self.release['assets']]})
                self.assert_unchanged(before)

    def test_bad_tag_object_never_downloads_pair(self):
        self.run_install()
        before = self.snapshot()
        for obj in (None, {}, dict(type='commit', sha='oops'), dict(type='commit', sha=1)):
            with self.subTest(obj=obj):
                self.write_json('tag', dict(ref='refs/tags/v1.3.6', object=obj))
                self.assert_unchanged(before)
                self.assertEqual(len(self.requests()), 2)

    def test_wrong_repository_or_owner_refuses_without_mutation(self):
        self.run_install()
        before = self.snapshot()
        good = json.loads((self.fixtures / 'repository').read_text())
        for changes in (dict(id=1), dict(full_name='attacker/foreign'),
                        dict(owner=dict(login='attacker', id=102687702)),
                        dict(owner=dict(login='xPROMSx', id=1))):
            with self.subTest(changes=changes):
                self.write_json('repository', good | changes)
                self.assert_unchanged(before)
                self.assertEqual(self.requests(), [])

    def test_same_major_112_upgrade_equal_reinstall_with_cache_and_downgrades(self):
        self.candidate('1.1.2', legacy=True)
        self.run_install(True, '--version', 'v1.1.2')
        helper = self.root / 'opt/manager/lib/safety.py'
        self.candidate('1.3.6')
        for _ in range(2):
            py_compile.compile(str(helper), doraise=True)
            before = self.snapshot()
            source = self.fixtures / 'safety.py'
            saved = source.read_bytes()
            source.unlink()
            self.assert_unchanged(before)
            source.write_bytes(saved)
            self.run_install()
            self.assertFalse((helper.parent / '__pycache__').exists())
        self.candidate('1.3.5')
        result = self.assert_unchanged(self.snapshot())
        self.assertIn(b'automatic downgrade refused', result.stderr)
        self.run_install(True, '--version', 'v1.3.5')
