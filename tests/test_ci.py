"""Scope/gate refusal and inventory reachability regressions; no runtime suite."""
import ast
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import yaml

import ci_docs
import ci_manifest
import ci_plan
import three_x_ui

ROOT = Path(__file__).resolve().parents[1]


class PlanTests(unittest.TestCase):
    def test_docs_only_paths(self):
        readmes = ['README.md', 'README.en.md', 'README.ru.md', 'README_AR.md',
                   'README_ES.md', 'README_FA.md', 'README_TR.md', 'README_ZH_CN.md']
        self.assertTrue(all((ROOT/name).is_file() for name in readmes))
        for paths in ([name] for name in readmes):
            with self.subTest(paths=paths): self.assertTrue(ci_plan.paths_plan(paths))
        self.assertTrue(ci_plan.paths_plan(readmes + ['docs/OPERATIONS.md', 'docs/CI-COVERAGE.md']))

    def test_every_other_or_empty_path_is_not_docs(self):
        for path in ('install.sh', 'telemt-web-manager.sh', 'lib/safety.py', 'tests/test_ci.py',
                     '.github/workflows/checks.yml', 'assets/fake-sites/cover.css', 'LICENSE',
                     'unknown', 'docs-other/file.md', 'README_DE.md', 'README.en.md.bak',
                     'AGENTS.md', 'CLAUDE.md', 'CONTRIBUTING.md'):
            for paths in ([path], *([readme, path] for readme in
                                   ('README.md', 'README_AR.md', 'README_ES.md', 'README_FA.md',
                                    'README_TR.md', 'README_ZH_CN.md', 'README.en.md', 'README.ru.md'))):
                with self.subTest(paths=paths): self.assertFalse(ci_plan.paths_plan(paths))
        self.assertFalse(ci_plan.paths_plan([]))

    def test_uncertainty_refuses_all_modes(self):
        for base, head, event in (('', 'a'*40, 'push'), ('0'*40, 'a'*40, 'push'),
                                  ('bad', 'a'*40, 'pull_request'), ('a'*40, '', 'push'),
                                  ('a'*40, 'b'*40, 'unknown')):
            with self.subTest(base=base, event=event), self.assertRaises(ValueError):
                ci_plan.classify(base, head, event, internal=True, branch='fix/1')
        for failure in (subprocess.CalledProcessError(1, 'git'), subprocess.TimeoutExpired('git', 15),
                        OSError(), [b'c'*40]):
            with patch.object(subprocess, 'check_output', side_effect=failure), self.assertRaises(ValueError):
                ci_plan.classify('a'*40, 'b'*40, 'pull_request', '.', True, 'fix/1')
        for raw in (b'', b'\0', b'bad\0docs/a.md\0', b'bad\0docs/a.md', b'\xff'):
            with patch.object(subprocess, 'check_output', side_effect=[b'a'*40, b'b'*40, raw]):
                with self.assertRaises(ValueError):
                    ci_plan.classify('a'*40, 'b'*40, 'push')

    def test_gate_matrix_from_registered_jobs(self):
        # Independent of the planner's job constants and skip logic.
        jobs = {e['job'] for e in json.loads((ROOT/'tests/suites.json').read_text())['entrypoints']} - {'required'}
        common = {'scope', 'identity', 'static'}
        for event, mode, active in (
                ('pull_request', 'DOCS_ONLY', common), ('push', 'DOCS_ONLY', common),
                ('pull_request', 'FAST', common | {'contracts'}),
                ('push', 'FAST', common | {'contracts', 'regression'}),
                ('pull_request', 'FULL', jobs), ('push', 'FULL', jobs)):
            healthy = {j: {'result': 'success' if j in active else 'skipped'} for j in jobs}
            self.assertTrue(ci_plan.gate(mode, event, healthy))
            self.assertFalse(ci_plan.gate(mode, event, dict(healthy, unknown={'result': 'success'})))
            for job in jobs:
                for result in ('failure', 'cancelled', 'skipped', 'success', '', None):
                    if result != healthy[job]['result']:
                        with self.subTest(mode=mode, event=event, job=job, result=result):
                            self.assertFalse(ci_plan.gate(mode, event, healthy | {job: {'result': result}}))
                needs = healthy.copy()
                del needs[job]
                self.assertFalse(ci_plan.gate(mode, event, needs))
        self.assertFalse(ci_plan.gate(None, event, healthy))
        self.assertFalse(ci_plan.gate('FULL', event, []))


class RouteTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git('init')
        self.git('config', 'user.email', 'ci@example.invalid')
        self.git('config', 'user.name', 'CI')
        self.base = self.commit('base', 'README.md')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, stderr=subprocess.DEVNULL, text=True).strip()

    def commit(self, message, *paths):
        for name in paths:
            path = self.root/name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('a') as stream:
                stream.write('change\n')
        self.git('add', '-A')
        self.git('commit', '-m', message)
        return self.git('rev-parse', 'HEAD')

    def mode(self, head, branch='fix/1', internal=True, event='pull_request'):
        return ci_plan.classify(self.base, head, event, self.root, internal, branch)['mode']

    def test_local_and_main_paths(self):
        for paths in [('install.sh',), ('lib/safety.py', 'tests/test_safety.py'), ('tests/acme.sh',),
                      ('tests/uninstall.sh',), ('tests/update_boot_guest.py',), ('AGENTS.md',),
                      ('tests/ci_plan.py', '.github/workflows/checks.yml'), ('tools/ci.py',),
                      ('unknown',), ('README.md', 'install.sh'), ('tests/test_ci.py',)]:
            head = self.commit('change\n\nTWPM-CI: local', *paths)
            with self.subTest(paths=paths):
                self.assertEqual(self.mode(head), 'FAST')
                self.assertEqual(self.mode(head, 'full/twpm-ci-final'), 'FAST')
                self.assertEqual(self.mode(head, event='push'), 'FAST')
                self.assertEqual(self.mode(head, internal=False), 'FULL')
            self.base = head

    def test_exact_head_and_cloud_selection(self):
        local = self.commit('first\n\nTWPM-CI: local', 'install.sh')
        plain = self.commit('second', 'install.sh')
        github = self.commit('third\n\nTWPM-CI: github', 'install.sh')
        for branch in ('fix/1', 'codex/example'):
            with self.subTest(branch=branch):
                self.assertEqual(self.mode(github, branch), 'FULL')
        self.assertEqual(self.mode(local, 'full/twpm-ci-final'), 'FAST')
        self.assertEqual(self.mode(plain, 'full/task'), 'FULL')
        self.assertEqual(self.mode(plain, internal=False), 'FULL')
        self.assertEqual(self.mode(plain, event='push'), 'FAST')
        self.assertEqual(self.mode(github, event='push'), 'FAST')
        with self.assertRaises(ValueError):
            self.mode(plain)
        self.base = local
        with self.assertRaises(ValueError):
            self.mode(plain)

    def test_documentation_modes_and_file_types(self):
        doc = self.commit('docs', 'README.md', 'README_AR.md', 'README_ZH_CN.md', 'docs/a.md')
        self.assertEqual(self.mode(doc), 'DOCS_ONLY')
        self.assertEqual(self.mode(doc, event='push'), 'DOCS_ONLY')
        self.assertEqual(self.mode(doc, internal=False), 'FULL')
        self.assertEqual(self.mode(doc, 'full/docs'), 'FULL')
        local = self.commit('docs\n\nTWPM-CI: local', 'README.md')
        self.assertEqual(self.mode(local, 'full/docs'), 'DOCS_ONLY')
        self.assertEqual(self.mode(local, internal=False), 'FULL')
        self.assertEqual(self.mode(self.commit('docs\n\nTWPM-CI: github', 'README.md')), 'FULL')
        self.base = self.git('rev-parse', 'HEAD')
        (self.root/'docs/a.md').chmod(0o755)
        executable = self.commit('mode\n\nTWPM-CI: local')
        self.assertEqual(self.mode(executable), 'FAST')
        self.assertEqual(self.mode(executable, event='push'), 'FAST')
        self.base = executable
        (self.root/'docs/link').symlink_to('a.md')
        self.assertEqual(self.mode(self.commit('link\n\nTWPM-CI: local')), 'FAST')
        self.base = self.commit('product', 'runtime.sh')
        (self.root/'runtime.sh').rename(self.root/'docs/moved.md')
        moved = self.commit('move\n\nTWPM-CI: local')
        self.assertEqual(self.mode(moved), 'FAST')
        self.assertEqual(self.mode(moved, event='push'), 'FAST')

    def test_invalid_and_non_trailers(self):
        for block in ('local\nTWPM-CI: local', 'local\nTWPM-CI: github', 'local\nTWPM-CI:',
                      'github\ntwpm-ci: local', 'other', '', 'local\n continuation'):
            head = self.commit('test\n\nTWPM-CI: ' + block, 'install.sh')
            with self.subTest(block=block), self.assertRaises(ValueError):
                self.mode(head, 'full/task')
            self.assertEqual(self.mode(head, internal=False), 'FULL')
        for message in ('TWPM-CI: local', 'title\n\nTWPM-CI: local\n\nordinary body'):
            head = self.commit(message, 'install.sh')
            with self.assertRaises(ValueError):
                self.mode(head)

    def test_cli_rechecks_origin_mode_and_results(self):
        head = self.commit('local\n\nTWPM-CI: local', 'install.sh')
        (self.root/'install.sh').unlink()
        deleted = self.commit('delete\n\nTWPM-CI: local')
        plain = self.commit('no route', 'tools/ci.py')
        jobs = set(yaml.safe_load((ROOT/'.github/workflows/checks.yml').read_text())['jobs']) - {'required'}
        common = {'scope', 'identity', 'static', 'contracts'}

        def run(operation, mode, active, **changes):
            needs = {j: {'result': 'success' if j in active else 'skipped'} for j in jobs}
            env = dict(os.environ, CI_BASE=head, CI_HEAD=deleted, CI_INTERNAL='true', CI_BRANCH='fix/1',
                       CI_EVENT='pull_request', CI_MODE=mode, CI_NEEDS=json.dumps(needs))
            env.pop('GITHUB_OUTPUT', None)
            env.update(changes)
            return subprocess.run(['python3', str(ROOT/'tests/ci_plan.py'), operation], cwd=self.root,
                                  env=env, capture_output=True)

        for event in ('pull_request', 'push'):
            for regression in (False, True):
                active = common | ({'regression'} if regression else set())
                result = run('gate', 'FAST', active, CI_EVENT=event)
                self.assertEqual(result.returncode == 0, (event == 'push') == regression)
        for raw, mode in (('{', 'FAST'), ('{}', 'FAST'), ('{}', 'FULL'), ('{}', 'DOCS_ONLY'), ('{}', 'unknown')):
            result = run('gate', mode, common, CI_NEEDS=raw)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'FAIL', result.stdout)
        self.assertEqual(run('gate', 'FULL', jobs, CI_INTERNAL='false').returncode, 0)
        self.assertNotEqual(run('gate', 'FAST', common, CI_INTERNAL='false').returncode, 0)
        self.assertNotEqual(run('gate', 'FULL', jobs, CI_EVENT='push').returncode, 0)
        self.assertNotEqual(run('gate', 'FULL', jobs).returncode, 0)
        self.assertNotEqual(run('gate', 'FAST', common, CI_BRANCH='full/task', CI_HEAD=plain).returncode, 0)
        self.assertEqual(run('gate', 'FULL', jobs, CI_BRANCH='full/task', CI_HEAD=plain).returncode, 0)
        invalid = self.commit('change\n\nTWPM-CI: private-value', 'install.sh')
        for changes in (dict(CI_HEAD=invalid), dict(CI_INTERNAL=''), dict(CI_INTERNAL='unknown'), dict(CI_BRANCH=''),
                        dict(CI_HEAD=plain), dict(CI_HEAD=head), dict(CI_HEAD='f'*40), dict(CI_EVENT='unknown')):
            with self.subTest(changes=changes):
                for operation in ('classify', 'gate'):
                    result = run(operation, 'FULL', jobs, **changes)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(b'FAIL', result.stdout)
                    self.assertNotIn(b'"mode"', result.stdout)
                    self.assertNotIn(b'private-value', result.stdout + result.stderr)


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT/'tests', self.root/'tests', ignore=shutil.ignore_patterns('__pycache__'))
        (self.root/'tools').mkdir()
        shutil.copyfile(ROOT/'tools/ci.py', self.root/'tools/ci.py')
        (self.root/'.github/workflows').mkdir(parents=True)
        shutil.copyfile(ROOT/'.github/workflows/checks.yml', self.root/'.github/workflows/checks.yml')

    def test_complete_current_inventory(self):
        self.assertEqual(ci_manifest.check()['orphan_tests'], 0)

    def test_missing_origin_cannot_default_to_external(self):
        path = self.root/'.github/workflows/checks.yml'
        workflow = yaml.safe_load(path.read_text())
        workflow['env']['CI_INTERNAL'] = '${{ github.event.pull_request.head.repo.full_name == github.repository }}'
        path.write_text(yaml.safe_dump(workflow))
        with self.assertRaises(AssertionError):
            ci_manifest.check(self.root)

    def test_registered_platforms_and_contracts(self):
        entries = json.loads((ROOT/'tests/suites.json').read_text())['entrypoints']
        self.assertCountEqual([e['command'].split()[-1] for e in entries if e['path'] == 'tests/update_boot.sh'],
                              ['24.04', '26.04', 'debian13'])
        self.assertEqual([Path(e['path']).stem for e in entries if e['job'] == 'contracts'],
                         ['bootstrap_versions', 'preflight', 'versions', 'contracts', 'locks'])

    def test_split_lifecycle_cannot_omit_a_profile(self):
        path = self.root/'.github/workflows/checks.yml'
        original = yaml.safe_load(path.read_text())
        for job in ('uninstall_includes_1', 'uninstall_standard_2'):
            for defect in ('missing-job', 'serial', 'inside-lifecycle'):
                value = copy.deepcopy(original)
                target = value['jobs'][job]
                if defect == 'missing-job': del value['jobs'][job]
                elif defect == 'serial': target['needs'] = ['lifecycle']
                else: value['jobs']['lifecycle']['steps'].append(copy.deepcopy(target['steps'][-1]))
                path.write_text(yaml.safe_dump(value))
                with self.subTest(job=job, defect=defect), self.assertRaises((AssertionError, KeyError)):
                    ci_manifest.check(self.root)

    def test_manifest_cannot_lose_or_duplicate_a_part(self):
        path = self.root/'tests/suites.json'
        original = json.loads(path.read_text())
        for defect in ('lost', 'duplicate', 'wrong-command'):
            entries = copy.deepcopy(original['entrypoints'])
            target = next(e for e in entries if e['job'] == 'nginx_2')
            if defect == 'lost':
                entries.remove(target)
            elif defect == 'duplicate':
                entries.append(target)
            else:
                target['command'] = 'echo ignored'
            path.write_text(json.dumps(dict(original, entrypoints=entries)))
            with self.subTest(defect=defect), self.assertRaises(AssertionError):
                ci_manifest.check(self.root)

    def test_matching_workflow_and_manifest_cannot_silently_drop_coverage(self):
        path = self.root/'.github/workflows/checks.yml'
        meta = self.root/'tests/suites.json'
        workflow = yaml.safe_load(path.read_text())
        manifest = json.loads(meta.read_text())
        for token, replacement in [('bash tests/fresh.sh', 'bash tests/fresh.sh || true'),
                                   ('bash tests/fresh.sh', 'bash tests/fresh.sh --help'),
                                   ('bash tests/locks.sh', 'bash tests/locks.sh --help'),
                                   ('python3 tests/update_bootstrap.py', 'python3 tests/update_bootstrap.py --help'),
                                   ('bash tests/three-x-ui.sh --part 2', 'bash tests/three-x-ui.sh --part 1'),
                                   ('bash tests/update_boot.sh 24.04', 'bash tests/update_boot.sh 26.04')]:
            path.write_text(yaml.safe_dump(workflow).replace(token, replacement))
            meta.write_text(json.dumps(manifest).replace(token, replacement))
            with self.subTest(token=token), self.assertRaises(AssertionError):
                ci_manifest.check(self.root)
        for job, command in [('arm', 'update_provenance.py'), ('telemt', 'pinned.sh --versions')]:
            value = copy.deepcopy(workflow)
            steps = value['jobs'][job]['steps']
            steps[:] = [s for s in steps if command not in s.get('run', '')]
            entries = [e for e in manifest['entrypoints'] if e['job'] != job or command not in e['command']]
            path.write_text(yaml.safe_dump(value))
            meta.write_text(json.dumps(dict(manifest, entrypoints=entries)))
            with self.subTest(command=command), self.assertRaises(AssertionError):
                ci_manifest.check(self.root)

    def test_split_cannot_replay_or_bypass_a_contract(self):
        workflow = self.root/'.github/workflows/checks.yml'
        meta = self.root/'tests/suites.json'
        original = yaml.safe_load(workflow.read_text())
        inventory = json.loads(meta.read_text())
        runner = self.root/'tests/run.sh'
        source = runner.read_text()
        for defect in ('replay', 'shell', 'hidden', 'root', 'moved', 'inside-run'):
            runner.write_text(source)
            value, manifest = copy.deepcopy((original, inventory))
            steps = value['jobs']['contracts']['steps']
            contract = next(e for e in manifest['entrypoints'] if e['job'] == 'contracts')
            if defect == 'inside-run':
                runner.write_text(source + contract['command'] + '\n')
            elif defect == 'moved':
                contract['job'] = 'lifecycle'
                step = next(s for s in steps if s.get('run') == contract['command'])
                steps.remove(step)
                value['jobs']['lifecycle']['steps'].insert(3, step)
            elif defect == 'shell':
                steps[-1]['shell'] = 'true {0}'
            elif defect == 'hidden':
                steps.append({'run': 'bash tests/locks.sh # tests/ci_apt.sh'})
            elif defect == 'replay':
                value['jobs']['lifecycle']['steps'].append({'run': contract['command']})
                manifest['entrypoints'].append(dict(contract, job='lifecycle'))
            else:
                step = next(s for s in steps if s.get('run') == contract['command'])
                step['run'] = contract['command'] = 'sudo ' + contract['command']
            workflow.write_text(yaml.safe_dump(value))
            meta.write_text(json.dumps(manifest))
            with self.subTest(defect=defect), self.assertRaises(AssertionError):
                ci_manifest.check(self.root)

    def test_concurrency_cancels_only_older_runs_of_the_same_pr(self):
        workflow = yaml.safe_load((ROOT/'.github/workflows/checks.yml').read_text())
        concurrency = workflow['concurrency']
        self.assertEqual(concurrency['cancel-in-progress'], "${{ github.event_name == 'pull_request' }}")
        self.assertEqual(concurrency['group'], '${{ github.workflow }}-${{ github.event_name }}-${{ github.event.pull_request.number || github.run_id }}')
        def group(event, pr, run):
            # Resolve the three literal substitutions, including GHA's || fallback.
            return concurrency['group'].replace('${{ github.workflow }}', 'checks').replace(
                '${{ github.event_name }}', event).replace(
                '${{ github.event.pull_request.number || github.run_id }}', str(pr or run))
        self.assertEqual(group('pull_request', 7, 100), group('pull_request', 7, 101))
        self.assertNotEqual(group('pull_request', 7, 100), group('pull_request', 8, 101))
        # A shared main group can cancel pending runs even with cancellation false.
        self.assertNotEqual(group('push', None, 100), group('push', None, 101))
        self.assertNotEqual(group('pull_request', 100, 101), group('push', None, 100))
        for job in workflow['jobs'].values(): self.assertNotIn('concurrency', job)

    def test_static_checks_both_workflow_extensions_without_git(self):
        source = (ROOT/'tests/ci_static.sh').read_text()
        # Run only the invocation after extraction, without downloading tools or recursing.
        invocation = source.split('tar -xzf', 1)[1].split('\n', 1)[1].split('python3 -m unittest', 1)[0]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workflows = root/'.github/workflows'
            workflows.mkdir(parents=True)
            lint = root/'actionlint'
            lint.write_text('#!/bin/bash\necho "$@" >> calls\n'
                            'for file; do [[ -f $file && $(cat "$file") == valid ]] || exit 1; done\n')
            lint.chmod(0o755)
            for names, bad in [(('a.yml',), ''), (('b.yaml',), ''), (('a.yml', 'b.yaml'), ''),
                               (('a.yml', 'b.yaml'), 'b.yaml'), (('a.yml', 'b.yaml'), 'a.yml')]:
                with self.subTest(names=names, bad=bad):
                    for name in names:
                        (workflows/name).write_text('invalid' if name == bad else 'valid')
                    calls = root/'calls'
                    calls.write_text('')
                    result = subprocess.run(['bash', '-ec', 'directory=$PWD\n' + invocation], cwd=root,
                                            capture_output=True)
                    self.assertEqual(result.returncode == 0, not bad)
                    self.assertEqual(len(calls.read_text().splitlines()), 1)
                    self.assertCountEqual(calls.read_text().split(), ['.github/workflows/' + n for n in names])
                for file in workflows.iterdir():
                    file.unlink()

    def test_kvm_preserves_guest_budget_and_container_isolation(self):
        source = (ROOT/'tests/update_boot_host.py').read_text()
        command = next(node.value for node in ast.walk(ast.parse(source))
                       if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name)
                       and target.id == 'command' for target in node.targets))
        qemu = next(i for i, node in enumerate(command.elts)
                    if isinstance(node, ast.Constant) and node.value == 'qemu-system-x86_64')
        self.assertEqual(ast.unparse(command.elts[qemu-1]), 'image')
        tokens = [node.value for node in command.elts if isinstance(node, ast.Constant)]
        for option, value in (('-accel', 'kvm'), ('-cpu', 'max'), ('-m', '1536'), ('-smp', '2')):
            self.assertEqual(tokens[tokens.index(option)+1], value)
        for token in ('--device=/dev/kvm', '--network=none', '--cap-drop=ALL',
                      '--cap-add=DAC_OVERRIDE', '--security-opt=no-new-privileges'):
            self.assertIn(token, tokens)
        self.assertNotIn('--privileged', tokens)
        self.assertIn('deadline=time.monotonic()+1200', source)

    def test_unregistered_shell_python_helper_and_fixture_refused(self):
        for name in ('new.sh', 'new.py', 'helper.py', 'fixtures/unknown.txt'):
            path = self.root/'tests'/name; path.write_text('new')
            with self.subTest(name=name), self.assertRaises(AssertionError): ci_manifest.check(self.root)
            path.unlink()

    def test_new_test_module_is_automatically_discovered(self):
        (self.root/'tests/test_new.py').write_text('import unittest\n')
        self.assertEqual(ci_manifest.check(self.root)['discovered'], ci_manifest.check()['discovered'] + 1)

    def test_registered_but_unexecuted_suite_refused(self):
        path = self.root/'.github/workflows/checks.yml'
        path.write_text(path.read_text().replace('bash tests/fresh.sh', 'echo omitted fresh'))
        with self.assertRaises(AssertionError): ci_manifest.check(self.root)

    def test_commented_or_echoed_suite_is_not_execution(self):
        path = self.root/'.github/workflows/checks.yml'; original = yaml.safe_load(path.read_text())
        for command in ('# bash tests/fresh.sh', 'echo "bash tests/fresh.sh"'):
            value = copy.deepcopy(original)
            step = next(step for step in value['jobs']['lifecycle']['steps']
                        if step.get('run') == 'bash tests/fresh.sh')
            step['run'] = command
            path.write_text(yaml.safe_dump(value))
            with self.subTest(command=command), self.assertRaises(AssertionError): ci_manifest.check(self.root)

    def test_missing_helper_edge_refused(self):
        path = self.root/'tests/three-x-ui.sh'
        path.write_text(path.read_text().replace('bash tests/nginx-rollback.sh', 'echo omitted rollback'))
        with self.assertRaises(AssertionError): ci_manifest.check(self.root)

    def test_broken_discovery_refused(self):
        path = self.root/'tests/run.sh'; path.write_text(path.read_text().replace("'test_*.py'", "'test_safety.py'"))
        with self.assertRaises(AssertionError): ci_manifest.check(self.root)

    def test_commented_discovery_in_either_suite_refused(self):
        for script in ('run.sh', 'ci_static.sh'):
            path = self.root/'tests'/script
            original = path.read_text()
            path.write_text(original.replace('python3 -m unittest', '# python3 -m unittest'))
            with self.subTest(script=script), self.assertRaises(AssertionError):
                ci_manifest.check(self.root)
            path.write_text(original)

    def test_identity_event_cannot_be_overridden(self):
        path = self.root/'.github/workflows/checks.yml'
        original = yaml.safe_load(path.read_text())
        for level in ('job', 'step'):
            workflow = copy.deepcopy(original)
            job = workflow['jobs']['identity']
            target = job if level == 'job' else job['steps'][-1]
            target['env'] = {'CI_EVENT': 'push'}
            path.write_text(yaml.safe_dump(workflow))
            with self.subTest(level=level), self.assertRaises(AssertionError):
                ci_manifest.check(self.root)

    def test_gate_omission_or_optimistic_job_condition_refused(self):
        path = self.root/'.github/workflows/checks.yml'; original = yaml.safe_load(path.read_text())
        for field in ('needs', 'condition'):
            value = copy.deepcopy(original)
            if field == 'needs': value['jobs']['required']['needs'].remove('system24')
            else: value['jobs']['system24']['if'] = 'false'
            path.write_text(yaml.safe_dump(value))
            with self.assertRaises(AssertionError): ci_manifest.check(self.root)

    def test_conditional_skip_and_ignored_failure_refused(self):
        path = self.root/'.github/workflows/checks.yml'; original = yaml.safe_load(path.read_text())
        for defect in ('step-if', 'ignored', 'gate-bypass'):
            value = copy.deepcopy(original)
            if defect == 'step-if': value['jobs']['regression']['steps'][-1]['if'] = 'false'
            elif defect == 'ignored': value['jobs']['regression']['continue-on-error'] = True
            else: value['jobs']['required']['steps'][-1]['run'] += ' || true'
            path.write_text(yaml.safe_dump(value))
            with self.assertRaises(AssertionError): ci_manifest.check(self.root)

    def test_v217_matrix_has_independent_ipv6_and_vision_flags(self):
        expected = {'v2.1.7': (True, True), 'v2.1.7-ipv4': (False, True),
                    'v2.1.7-no-vision': (True, False), 'v2.1.7-ipv4-no-vision': (False, False)}
        self.assertEqual(three_x_ui.V217_OPTIONS, expected)
        for profile in expected:
            self.assertEqual(three_x_ui.PROFILES[profile],
                             ('2ae180bb36efdc1af36912fd96c673e9e7d9055a',
                              'f93b6c0178e125294ff514adca15c6d00bc591cf'))

    def test_local_upstream_source_is_hash_checked_and_never_executed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'assets/vision/managed.py'
            path.parent.mkdir(parents=True)
            data = b'raise AssertionError("upstream must never execute")\n'
            path.write_bytes(data)
            blob = hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()
            with patch.object(three_x_ui.urllib.request, 'urlopen', side_effect=AssertionError('offline')):
                self.assertEqual(three_x_ui.source_bytes('assets/vision/managed.py',
                                 three_x_ui.V217_COMMIT, blob, directory), data)
                with self.assertRaises(ValueError):
                    three_x_ui.source_bytes('assets/vision/managed.py', three_x_ui.V217_COMMIT,
                                            '0' * 40, directory)
                path.unlink()
                with self.assertRaises(FileNotFoundError):
                    three_x_ui.source_bytes('assets/vision/managed.py', three_x_ui.V217_COMMIT,
                                            blob, directory)

    def test_vision_templates_use_only_literal_substitutions(self):
        # Minimal AST-contract sample, not an alternative integration config.
        source = '''MARKER = '# fixture\\n'
raise AssertionError('upstream must never execute')
def stream_config(text, domain, port):
    anchor = 'map $ssl_preread_server_name $sni_name {\\n    hostnames;\\n'
    return text.replace(anchor, anchor + f'    {domain} vision;\\n') + f'\\nupstream vision {{ server 127.0.0.1:{port}; }}\\n'
def fallback_config(domain, port, root='/var/www/html'):
    return MARKER + f'fallback {domain} {port} {root}'
def acme_config(domain, ipv6=None):
    listener = '    listen [::]:80;\\n' if ipv6 else ''
    return MARKER + f'acme {domain} {listener}'
'''
        for ipv6 in (False, True):
            stream, fallback, acme = three_x_ui.vision_configs(source,
                'map $ssl_preread_server_name $sni_name {\n    hostnames;\n}\n', ipv6)
            self.assertIn('vision.example.com vision;', stream)
            self.assertIn('127.0.0.1:10443', stream)
            self.assertEqual(fallback, '# fixture\nfallback vision.example.com 10444 /var/www/html')
            self.assertEqual('[::]:80' in acme, ipv6)
        with self.assertRaises(ValueError):
            three_x_ui.vision_configs(source.replace('{root}', '{danger()}'),
                'map $ssl_preread_server_name $sni_name {\n    hostnames;\n}\n', False)


class DocumentationTests(unittest.TestCase):
    def test_current_links_and_anchors(self):
        self.assertGreater(ci_docs.check(), 0)

    def test_missing_target_and_anchor_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'README.md'
            for link in ('[missing](absent.md)', '[missing](#absent)'):
                path.write_text(link)
                with self.assertRaises(AssertionError): ci_docs.check(directory)


if __name__ == '__main__':
    unittest.main()
