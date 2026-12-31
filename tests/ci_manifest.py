"""Inventory and explicit execution-path check; this does not execute suites."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

import yaml

from ci_plan import FULL_ONLY, REQUIRED, SYSTEM

ROOT = Path(__file__).resolve().parents[1]


def check(root=ROOT):
    root = Path(root)
    manifest = json.loads((root / 'tests/suites.json').read_text())
    workflow = yaml.safe_load((root / '.github/workflows/checks.yml').read_text())
    jobs = workflow['jobs']
    assert manifest['schema'] == 1
    assert set(jobs) == {*REQUIRED, 'required'}, 'unexpected/missing job'
    assert jobs['identity']['name'] == 'CI / Commit identity'
    assert jobs['identity'].get('if') is None, 'identity check must run on every event'
    assert jobs['identity'].get('needs') is None, 'identity check must not depend on scope'
    assert workflow['env'] == {
        'PYTHONDONTWRITEBYTECODE': '1',
        'CI_BASE': '${{ github.event.pull_request.base.sha || github.event.before }}',
        'CI_HEAD': '${{ github.event.pull_request.head.sha || github.sha }}',
        'CI_EVENT': '${{ github.event_name }}',
        'CI_INTERNAL': ('${{ github.event.pull_request.head.repo.full_name && github.event.pull_request.head.sha && '
                        'github.event.pull_request.head.repo.full_name == github.repository }}'),
        'CI_BRANCH': '${{ github.head_ref }}'}
    assert jobs['scope']['outputs'] == {'mode': '${{ steps.plan.outputs.mode }}'}
    assert jobs['required']['name'] == 'CI / Required'
    assert jobs['required']['if'] in ('always()', '${{ always() }}')
    assert set(jobs['required']['needs']) == set(REQUIRED), 'gate omitted a job'
    assert 'defaults' not in workflow
    for name, job in jobs.items():
        assert 'defaults' not in job
        assert workflow['env'].keys().isdisjoint(job.get('env', {})), 'job overrides workflow inputs'
        checkout = job['steps'][0]
        assert re.fullmatch('actions/checkout@[0-9a-f]{40}', checkout['uses'])
        assert checkout['with']['ref'] == workflow['env']['CI_HEAD']
        assert checkout['with']['persist-credentials'] is False
        if name in ('scope', 'identity', 'required'):
            assert checkout['with']['fetch-depth'] == 0
        assert not job.get('continue-on-error', False), 'job failure is ignored'
        for step in job['steps']:
            assert workflow['env'].keys().isdisjoint(step.get('env', {})), 'step overrides workflow inputs'
            if 'TELEMT_TEST_GITHUB_TOKEN' in step.get('env', {}):
                assert step['run'] == 'bash tests/pinned.sh' or 'python3 tests/update_provenance.py ' in step['run']
            assert 'shell' not in step, 'step overrides command interpreter'
            assert 'if' not in step and not step.get('continue-on-error', False), 'step can bypass coverage'
    gate_step = jobs['required']['steps'][-1]
    assert gate_step['run'].strip() == 'python3 tests/ci_plan.py gate'
    assert gate_step['env'] == {'CI_MODE': '${{ needs.scope.outputs.mode }}',
                                'CI_NEEDS': '${{ toJSON(needs) }}'}
    for name in ('contracts', 'regression'):
        assert jobs[name]['needs'] == ['scope']
        assert jobs[name]['name'] == 'CI / ' + name.title()
    assert jobs['contracts']['if'] == "needs.scope.outputs.mode == 'FAST' || needs.scope.outputs.mode == 'FULL'"
    assert jobs['regression']['if'] == ("needs.scope.outputs.mode == 'FULL' || "
                                        "(github.event_name == 'push' && needs.scope.outputs.mode == 'FAST')")
    for job in FULL_ONLY:
        assert jobs[job]['needs'] == ['scope']
        assert jobs[job]['if'] == "needs.scope.outputs.mode == 'FULL'", 'FULL job can be skipped'
    assert 'if' not in jobs['scope'] and 'needs' not in jobs['scope']
    assert 'if' not in jobs['static'] and 'needs' not in jobs['static']
    assert workflow['permissions'] == {'contents': 'read'}
    events = workflow.get('on', workflow.get(True))
    assert set(events) == {'pull_request', 'push'}
    assert events['pull_request'] is None, 'workflow-level PR filtering forbidden'
    assert events['push'] == {'branches': ['main']}

    def commands(job):
        return '\n'.join(' '.join(step['run'].split()) for step in jobs[job]['steps'] if 'run' in step)

    entries = manifest['entrypoints']
    reachable = set(jobs) | {'tools/ci.py'}
    for job in jobs:
        # The local runner takes these exact standalone steps in workflow order.
        registered = [entry['command'] for entry in entries if entry['job'] == job]
        executed = [step['run'] for step in jobs[job]['steps']
                    if 'tests/' in step.get('run', '').replace('tests/ci_apt.sh', '')]
        assert registered and registered == executed, 'entrypoint mismatch: ' + job
        assert len(set(registered)) == len(registered), 'duplicate command: ' + job
    contracts = [e['path'] for e in entries if e['job'] == 'contracts']
    assert len(contracts) == 5 and all(p.endswith('.sh') for p in contracts)
    assert {e['path'] for e in entries if e['job'] == 'regression'} == {
        'tests/run.sh', 'tests/update_transactions.py', 'tests/update_bootstrap.py'}
    counts = Counter(e['path'] for e in entries)
    assert {path: n for path, n in counts.items() if n > 1} == {
        'tests/ci_plan.py': 2, 'tests/pinned.sh': 2, 'tests/uninstall.sh': 4,
        'tests/three-x-ui.sh': 2, 'tests/update_boot.sh': len(SYSTEM),
        'tests/update_provenance.py': len(SYSTEM) + 3}, 'unexpected suite repetitions'
    verification = {e['job']: e['command'] for e in entries if e['path'] == 'tests/update_provenance.py'}
    assert set(verification) == {*SYSTEM, 'arm', 'uninstall_standard_2', 'uninstall_includes_2'}
    assert len(set(verification.values())) == 1, 'provenance commands differ'
    for entry in entries:
        path, job = entry['path'], entry['job']
        assert job in jobs
        if job in ('contracts', 'regression'):
            prefix = '' if job == 'contracts' else 'sudo env PYTHONDONTWRITEBYTECODE=1 '
            interpreter = 'bash' if path.endswith('.sh') else 'python3'
            assert entry['command'] == f'{prefix}{interpreter} {path}', 'wrong privilege or arguments: ' + path
        if counts[path] == 1 and job not in ('identity', 'arm'):
            assert entry['command'].endswith(' ' + path), 'unexpected arguments: ' + path
        assert not re.search(r'[|;&<>#`\n]', entry['command']), 'expected a single command'
        assert re.fullmatch(r'(?:sudo (?:--preserve-env=\w+ )?(?:env (?:\w+=\S+ )+)?)?'
                            r'(?:bash|python3) ' + re.escape(entry['path']) + r'(?: .*)?', entry['command']), entry['path']
        reachable.add(entry['path'])

    # Independent runner IDs also prevent a successful sibling hiding a missing part.
    for part in (1, 2):
        assert commands(f'nginx_{part}').endswith(f'bash tests/three-x-ui.sh --part {part}')
        for profile in ('standard', 'includes'):
            suffix = ' --includes' if profile == 'includes' else ''
            assert commands(f'uninstall_{profile}_{part}').endswith(f'bash tests/uninstall.sh --part {part}' + suffix)
    for job, version in SYSTEM.items():
        assert commands(job).endswith('bash tests/update_boot.sh ' + version)
    assert [e['command'] for e in entries if e['path'] == 'tests/pinned.sh'] == [
        'bash tests/pinned.sh', 'bash tests/pinned.sh --versions']
    assert 'bash tests/uninstall.sh' not in commands('lifecycle')
    assert 'python3 tests/ci_plan.py gate' in commands('required')
    discovery = manifest['discovery']
    assert discovery == {'pattern': 'tests/test_*.py', 'entrypoint': 'tests/run.sh',
                         'command': "python3 -m unittest discover -s tests -p 'test_*.py' -v"}
    assert discovery['entrypoint'] in reachable
    runner = (root / discovery['entrypoint']).read_text()
    assert runner.splitlines().count(discovery['command']) == 1
    assert not any(path in runner for path in contracts), 'contract repeated in Regression'
    assert discovery['command'].replace('test_*', 'test_ci*') in (root / 'tests/ci_static.sh').read_text().splitlines()
    discovered = {str(p.relative_to(root)) for p in root.glob(discovery['pattern'])}
    assert discovered, 'empty discovery'

    pending = list(manifest['indirect_entrypoints']) + list(manifest['helpers']) + list(manifest['builds'])
    while pending:
        progressed = False
        for item in list(pending):
            parent = item['called_by']
            if parent not in reachable:
                continue
            source = commands(parent) if parent in jobs else '\n'.join(
                line for line in (root / parent).read_text().splitlines() if not line.lstrip().startswith('#'))
            assert item['reference'] in source, 'missing helper execution edge: ' + item['path']
            reachable.add(item['path']); pending.remove(item); progressed = True
        assert progressed, 'unreachable helper/build'
    groups = [set(e['path'] for e in entries), discovered,
              set(e['path'] for e in manifest['indirect_entrypoints']),
              set(e['path'] for e in manifest['helpers']), set(e['path'] for e in manifest['builds']),
              set(manifest['fixtures']), set(manifest['metadata'])]
    assert sum(map(len, groups)) == len(set().union(*groups)), 'ambiguous classification'
    known = set().union(*groups)
    actual = {str(p.relative_to(root)) for p in (root / 'tests').rglob('*') if p.is_file()
              and '__pycache__' not in p.parts and p.suffix != '.pyc'}
    assert actual == known, 'unclassified or missing tests: ' + repr(sorted(actual ^ known))
    return dict(files=len(actual), discovered=len(discovered), entrypoint_calls=len(entries),
                helpers=len(manifest['helpers']), builds=len(manifest['builds']), orphan_tests=0)


if __name__ == '__main__':
    try:
        print(json.dumps(check(), sort_keys=True))
    except (AssertionError, KeyError, ValueError, OSError, yaml.YAMLError) as error:
        print('CI manifest: FAIL: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
