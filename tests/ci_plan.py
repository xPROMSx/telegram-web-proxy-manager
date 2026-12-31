"""Conservative changed-path plan and the stable required-check decision."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

FAST = ('static', 'contracts', 'regression')
SYSTEM = {'system26': '26.04', 'system24': '24.04', 'debian13': 'debian13'}
FULL_ONLY = ('uninstall_standard_1', 'uninstall_includes_1', 'nginx_1', 'nginx_2',
             'lifecycle', 'telemt', 'uninstall_standard_2', 'uninstall_includes_2',
             *SYSTEM, 'arm')
REQUIRED = ('scope', 'identity', *FAST, *FULL_ONLY)
READMES = {'README.md', 'README.en.md', 'README.ru.md', 'README_AR.md',
           'README_ES.md', 'README_FA.md', 'README_TR.md', 'README_ZH_CN.md'}


def paths_plan(paths):
    return bool(paths) and all(p in READMES or p.startswith('docs/') for p in paths)


def mode_for(paths, event):
    if not paths:
        return 'FULL'
    if paths_plan(paths):
        return 'DOCS_ONLY'
    for path in paths:
        if (paths_plan([path]) or path in ('install.sh', 'telemt-web-manager.sh', 'lib/safety.py')
                or path.startswith(('assets/cover-sites-v0.3/', 'assets/fake-sites/'))
                or (re.fullmatch(r'tests/test_\w+\.py', path) and not path.startswith('tests/test_ci'))):
            continue
        if event == 'push' and (path.startswith(('tests/', '.github/workflows/')) or
                                path in ('AGENTS.md', 'CLAUDE.md', 'CONTRIBUTING.md', 'tools/ci.py')):
            continue
        return 'FULL'
    return 'FAST'


def classify(base, head, event, repository='.', internal=False, branch=''):
    full = dict(mode='FULL')
    if event not in ('pull_request', 'push'):
        return full | dict(reason='unknown event')
    if event == 'pull_request' and (not internal or not branch or branch.startswith('full/')):
        return full | dict(reason='external, unspecified or explicit full branch')
    if any(not re.fullmatch(r'[0-9a-f]{40}', sha or '') or sha == '0' * 40 for sha in (base, head)):
        return full | dict(reason='missing or invalid revision')
    try:
        for sha in (base, head):
            found = subprocess.check_output(['git', 'rev-parse', '--verify', sha + '^{commit}'],
                                            cwd=repository, stderr=subprocess.DEVNULL, timeout=15)
            if found.decode().strip() != sha:
                return full | dict(reason='revision identity differs')
        raw = subprocess.check_output(['git', 'diff', '--no-ext-diff', '--no-textconv',
                                       '--no-renames', '--raw', '--no-abbrev', '-z', base, head, '--'],
                                      cwd=repository, stderr=subprocess.DEVNULL, timeout=30)
        fields = raw.decode('utf-8').split('\0')
        if fields.pop() or not fields or len(fields) % 2:
            return full | dict(reason='invalid or empty diff')
        paths = []
        for metadata, path in zip(fields[::2], fields[1::2]):
            match = re.fullmatch(r':([0-7]{6}) ([0-7]{6}) [0-9a-f]{40} [0-9a-f]{40} [ADM]', metadata)
            if not path or not match:
                return full | dict(reason='invalid diff entry')
            if paths_plan([path]) and set(match.groups()) - {'000000', '100644'}:
                return full | dict(reason='non-regular or executable documentation')
            paths.append(path)
        return dict(mode=mode_for(paths, event))
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return full | dict(reason='diff unavailable')


def gate(mode, event, needs):
    skipped = {'FULL': (), 'DOCS_ONLY': ('contracts', 'regression', *FULL_ONLY)}
    if event in ('pull_request', 'push'):
        skipped['FAST'] = FULL_ONLY if event == 'push' else ('regression', *FULL_ONLY)
    if mode not in skipped or not isinstance(needs, dict) or set(needs) != set(REQUIRED):
        return False
    return all(isinstance(needs[job], dict) and needs[job].get('result') ==
               ('skipped' if job in skipped[mode] else 'success') for job in REQUIRED)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('operation', choices=('classify', 'gate'))
    args = parser.parse_args()
    event = os.getenv('CI_EVENT')
    result = classify(os.getenv('CI_BASE'), os.getenv('CI_HEAD'), event,
                      internal=os.getenv('CI_INTERNAL') == 'true', branch=os.getenv('CI_BRANCH'))
    if args.operation == 'gate':
        try:
            mode = os.getenv('CI_MODE')
            accepted = mode == result['mode'] and gate(mode, event, json.loads(os.environ.get('CI_NEEDS', '')))
        except (ValueError, TypeError):
            accepted = False
        print('CI / Required: ' + ('PASS' if accepted else 'FAIL'))
        raise SystemExit(0 if accepted else 1)
    print(json.dumps(result, sort_keys=True))
    if os.environ.get('GITHUB_OUTPUT'):
        with Path(os.environ['GITHUB_OUTPUT']).open('a') as output:
            output.write(f"mode={result['mode']}\n")


if __name__ == '__main__':
    main()
