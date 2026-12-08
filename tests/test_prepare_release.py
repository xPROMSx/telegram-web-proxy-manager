# xPROMSx — https://github.com/xPROMSx/telegram-web-proxy-manager
# SPDX-License-Identifier: GPL-3.0-only
"""Offline release preparation with real Git objects and no candidate execution."""
import hashlib
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import prepare_release as builder

ROOT = Path(__file__).resolve().parents[1]
TAG = 'v4.2.0'
SHELL = b'''#!/usr/bin/env bash
# Telegram Web Proxy Manager. fixture
set +x
set -Eeuo pipefail
umask 077
export LC_ALL=C
readonly SCRIPT_VERSION=@VERSION@
# (dev) outside the declaration
touch executed
'''
HELPER = b'''#!/usr/bin/env python3
"""Strict, read-only parsers and staged Nginx plans."""
UPDATE_MANAGER_VERSION = '@VERSION@'
other = '(dev)'
open('executed', 'w').close()
'''


class PrepareRelease(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name)
        self.git('init', '-q')
        self.git('config', 'user.name', 'Fixture')
        self.git('config', 'user.email', 'fixture@example.invalid')
        (self.repo / 'lib').mkdir()
        self.output = self.repo / 'output'
        self.shell = self.repo / 'telemt-web-manager.sh'
        self.helper = self.repo / 'lib/safety.py'

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=self.repo, capture_output=True,
                              check=True, text=True).stdout.strip()

    def pair(self, script=b'4.2.0', helper=b'4.2.0'):
        self.shell.write_bytes(SHELL.replace(b'@VERSION@', script))
        self.helper.write_bytes(HELPER.replace(b'@VERSION@', helper))

    def commit(self):
        self.git('add', 'telemt-web-manager.sh', 'lib')
        self.git('commit', '-qm', 'fixture')
        return self.git('rev-parse', 'HEAD')

    def run_builder(self, commit, *, tag=TAG, success=True, check_source=False):
        args = ['--check-source'] if check_source else ['--output', str(self.output)]
        result = subprocess.run([sys.executable, str(ROOT / 'tools/prepare_release.py'), tag, commit, *args],
                                cwd=self.repo, capture_output=True, timeout=10)
        self.assertEqual(result.returncode == 0, success, result.stderr.decode())
        self.assertFalse((self.repo / 'executed').exists())
        return result

    def assert_assets(self):
        expected = {'telemt-web-manager.sh': SHELL, 'safety.py': HELPER}
        self.assertEqual({p.name for p in self.output.iterdir()}, set(expected) | {'SHA256SUMS'})
        sums = (self.output / 'SHA256SUMS').read_text().splitlines()
        self.assertEqual(len(sums), 2)
        for name, content in expected.items():
            with self.subTest(name=name):
                asset = self.output / name
                self.assertEqual(asset.read_bytes(), content.replace(b'@VERSION@', b'4.2.0'))
                self.assertIn(f'{hashlib.sha256(asset.read_bytes()).hexdigest()}  {name}', sums)
                self.assertEqual(stat.S_IMODE(asset.stat().st_mode), 0o755 if name.endswith('.sh') else 0o644)
        self.assertEqual(stat.S_IMODE((self.output / 'SHA256SUMS').stat().st_mode), 0o644)

    def test_lightweight_tag_and_dirty_tree_are_independent(self):
        self.pair()
        commit = self.commit()
        self.git('tag', TAG, commit)
        self.shell.write_text('dirty working copy')
        self.helper.unlink()
        before = self.git('diff')
        self.run_builder(commit)
        self.assert_assets()
        self.assertEqual(self.git('diff'), before)
        self.assertEqual(self.git('rev-parse', 'HEAD'), commit)

    def test_annotated_tag_stamps_only_the_two_dev_fields(self):
        self.pair(b'(dev)', b'(dev)')
        commit = self.commit()
        self.run_builder(commit, check_source=True)
        self.assertEqual(self.git('tag'), '')
        self.assertFalse(self.output.exists())
        self.git('tag', '-am', 'fixture', TAG, commit)
        self.run_builder(commit)
        self.assert_assets()
        self.assertEqual(self.git('status', '--porcelain'), '?? output/')
        self.assertIn(b'readonly SCRIPT_VERSION=(dev)', self.shell.read_bytes())
        self.assertIn(b"UPDATE_MANAGER_VERSION = '(dev)'", self.helper.read_bytes())

    def test_requires_full_sha_stable_tag_and_exact_commit(self):
        self.pair()
        commit = self.commit()
        self.run_builder(commit, success=False)
        self.git('tag', '-am', 'fixture', TAG, commit)
        self.pair(b'(dev)', b'(dev)')
        other = self.commit()
        for tag, sha in ((TAG, other), (TAG, self.git('rev-parse', TAG)),
                         (TAG, commit[:8]), (TAG, 'a' * 40),
                         ('v4.2.0-rc.1', commit), ('v4.2.0+build', commit),
                         ('v04.2.0', commit), ('4.2.0', commit)):
            with self.subTest(tag=tag, sha=sha):
                self.run_builder(sha, tag=tag, success=False)
                self.assertFalse(self.output.exists())

    def test_invalid_source_pairs_and_ambiguous_declarations(self):
        for script, helper, path, extra in (
                (b'(dev)', b'4.2.0', None, b''),
                (b'(dev)', b'4.2.0', self.helper, b'other = """\nUPDATE_MANAGER_VERSION = \'(dev)\'\n"""\n'),
                (b'4.2.0', b'(dev)', None, b''),
                (b'4.2.0', b'4.2.1', None, b''),
                (b'4.2.1', b'4.2.1', None, b''),
                (b'04.2.0', b'04.2.0', None, b''),
                (b'(DEV)', b'(DEV)', None, b''),
                (b'4.2.0', b'4.2.0', self.shell, b'if then\n'),
                (b'4.2.0', b'4.2.0', self.helper, b'if :\n'),
                (b'(dev)', b'(dev)', self.shell, b'readonly SCRIPT_VERSION=4.2.0\n'),
                (b'(dev)', b'(dev)', self.helper, b"UPDATE_MANAGER_VERSION = '(dev)'\n")):
            with self.subTest(script=script, helper=helper, extra=extra):
                self.pair(script, helper)
                if path is not None:
                    path.write_bytes(path.read_bytes() + extra)
                commit = self.commit()
                self.git('tag', TAG, commit)
                self.run_builder(commit, success=False)
                self.assertFalse(self.output.exists())
                self.git('tag', '-d', TAG)
        self.pair()
        self.commit()
        self.helper.unlink()
        commit = self.commit()
        self.git('tag', TAG, commit)
        self.run_builder(commit, success=False)
        self.assertFalse(self.output.exists())

    def test_prepublication_check_builds_from_the_tag(self):
        self.pair()
        commit = self.commit()
        self.git('tag', TAG, commit)
        self.git('tag', 'v4.2.1', commit)
        for name in ('install.sh', 'tools/prepare_release.py', 'tests/bootstrap_versions.sh'):
            target = self.repo / name
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        self.pair(b'4.2.1', b'4.2.1')
        for tag, success in ((TAG, True), ('v4.2.1', False), ('v4.2.2', False)):
            with self.subTest(tag=tag):
                result = subprocess.run(['bash', 'tests/bootstrap_versions.sh', '--release-tag', tag],
                                        cwd=self.repo, capture_output=True, timeout=10)
                self.assertEqual(result.returncode == 0, success, result.stderr.decode())
        self.assertFalse((self.repo / 'executed').exists())

    def test_existing_output_and_partial_write_cleanup(self):
        self.pair()
        commit = self.commit()
        self.git('tag', TAG, commit)
        self.output.mkdir()
        sentinel = self.output / 'sentinel'
        sentinel.write_text('keep')
        self.run_builder(commit, success=False)
        self.assertEqual(list(self.output.iterdir()), [sentinel])
        self.assertEqual(sentinel.read_text(), 'keep')

        partial = self.repo / 'partial'
        real_write = Path.write_bytes

        def fail_sidecar(path, content):
            if path.name == 'SHA256SUMS':
                raise OSError('injected sidecar write failure')
            return real_write(path, content)

        with patch.object(Path, 'write_bytes', fail_sidecar):
            with self.assertRaisesRegex(OSError, 'injected sidecar'):
                builder.write_assets(partial, {'telemt-web-manager.sh': b'x', 'safety.py': b'y'})
        self.assertFalse(partial.exists())
        self.assertEqual(sentinel.read_text(), 'keep')
