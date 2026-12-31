"""Exact-commit CI route and the stable required-check decision."""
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


def classify(base, head, event, repository='.', internal=None, branch=''):
    if event not in ('pull_request', 'push'):
        raise ValueError('unknown event')
    if event == 'pull_request' and (not isinstance(internal, bool) or not branch):
        raise ValueError('missing PR origin or branch')
    if any(not re.fullmatch(r'[0-9a-f]{40}', sha or '') or sha == '0' * 40 for sha in (base, head)):
        raise ValueError('missing or invalid revision')

    def git(*args, timeout=15):
        try:
            return subprocess.check_output(['git', *args], cwd=repository, stderr=subprocess.DEVNULL,
                                           timeout=timeout).decode('utf-8')
        except (OSError, subprocess.SubprocessError, UnicodeError):
            raise ValueError(f'git {args[0]} failed or returned invalid data') from None

    for sha in (base, head):
        if git('rev-parse', '--verify', sha + '^{commit}').strip() != sha:
            raise ValueError('revision identity differs')
    raw = git('diff', '--no-ext-diff', '--no-textconv', '--no-renames', '--raw', '--no-abbrev',
              '-z', base, head, '--', timeout=30)
    fields = raw.split('\0')
    if fields.pop() or not fields or len(fields) % 2:
        raise ValueError('invalid or empty diff')
    docs = paths_plan(fields[1::2])
    for metadata, path in zip(fields[::2], fields[1::2]):
        match = re.fullmatch(r':([0-7]{6}) ([0-7]{6}) [0-9a-f]{40} [0-9a-f]{40} [ADMT]', metadata)
        if not path or not match:
            raise ValueError('invalid diff entry')
        if set(match.groups()) - {'000000', '100644'}:
            docs = False

    if event == 'push':
        return dict(mode='DOCS_ONLY' if docs else 'FAST')
    if not internal:
        return dict(mode='FULL')

    # Exact output includes Git's final newline. Multiple entries retain their NUL separator.
    route = git('log', '-1', '--format=%(trailers:key=TWPM-CI,only,separator=%x00)', head, '--')
    if route not in ('\n', 'TWPM-CI: local\n', 'TWPM-CI: github\n'):
        raise ValueError('expected one TWPM-CI trailer with value local or github')
    if route == 'TWPM-CI: github\n' or (route == '\n' and branch.startswith('full/')):
        return dict(mode='FULL')
    if docs:
        return dict(mode='DOCS_ONLY')
    if route == '\n':
        raise ValueError('choose TWPM-CI: local or TWPM-CI: github on the PR head commit')
    return dict(mode='FAST')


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
    internal = {'true': True, 'false': False}.get(os.getenv('CI_INTERNAL'))
    try:
        result = classify(os.getenv('CI_BASE'), os.getenv('CI_HEAD'), event,
                          internal=internal, branch=os.getenv('CI_BRANCH'))
    except ValueError as error:
        check = 'CI / Required' if args.operation == 'gate' else 'Plan / Scope'
        print(f'{check}: FAIL: {error}')
        raise SystemExit(1)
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
