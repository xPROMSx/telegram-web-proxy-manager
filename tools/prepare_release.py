#!/usr/bin/env python3
# xPROMSx — https://github.com/xPROMSx/telegram-web-proxy-manager
# SPDX-License-Identifier: GPL-3.0-only
"""Build stable manager release assets from a local Git commit."""
import argparse
import ast
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

INSTALLER = Path(__file__).resolve().parents[1] / 'install.sh'
SOURCES = {'telemt-web-manager.sh': 'telemt-web-manager.sh', 'safety.py': 'lib/safety.py'}


def git(*args):
    result = subprocess.run(['git', *args], capture_output=True, check=False)
    if result.returncode:
        raise ValueError('Git could not resolve ' + args[-1])
    return result.stdout


def read_pair(tag, commit, *, check_tag):
    if not re.fullmatch(r'v(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)', tag):
        raise ValueError('Expected a stable release tag vMAJOR.MINOR.PATCH')
    if not re.fullmatch(r'[0-9a-f]{40}', commit):
        raise ValueError('Expected a full Git commit SHA')
    if git('rev-parse', '--verify', f'{commit}^{{commit}}').decode().strip() != commit:
        raise ValueError('Expected the SHA of a commit object')
    if check_tag and git('rev-parse', '--verify', f'refs/tags/{tag}^{{commit}}').decode().strip() != commit:
        raise ValueError('Release tag does not resolve to the requested commit')

    files = {name: git('show', '--no-textconv', f'{commit}:{path}') for name, path in SOURCES.items()}
    shell = files['telemt-web-manager.sh']
    helper = files['safety.py']
    shell_dev = re.match(rb'(?:[^\n]*\n){6}readonly SCRIPT_VERSION=(\(dev\))\n', shell)
    try:
        module = ast.parse(helper)
    except SyntaxError as error:
        raise ValueError('Invalid Python syntax in lib/safety.py') from error
    helper_dev = [node.value for node in module.body
                  if isinstance(node, ast.Assign) and len(node.targets) == 1
                  and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'UPDATE_MANAGER_VERSION'
                  and isinstance(node.value, ast.Constant) and node.value.value == '(dev)']
    if shell_dev or helper_dev:
        if not shell_dev or len(helper_dev) != 1:
            raise ValueError('Expected one (dev) declaration in each source file')
        version = tag[1:].encode('ascii')
        start, end = shell_dev.span(1)
        files['telemt-web-manager.sh'] = shell[:start] + version + shell[end:]
        marker, = helper_dev
        lines = helper.splitlines(keepends=True)
        start = sum(map(len, lines[:marker.lineno - 1])) + marker.col_offset
        end = sum(map(len, lines[:marker.end_lineno - 1])) + marker.end_col_offset
        literal = helper[start:end]
        if literal not in (b"'(dev)'", b'"(dev)"'):
            raise ValueError('Expected an exact (dev) literal in lib/safety.py')
        files['safety.py'] = helper[:start] + literal[:1] + version + literal[-1:] + helper[end:]

    # Reuse the trusted installer's static verifier. The two Git blobs are data
    # throughout. bash -n checks syntax and the helper is parsed and compiled only.
    with tempfile.TemporaryDirectory(prefix='twpm-release-check-') as temporary:
        for name, content in files.items():
            (Path(temporary) / name).write_bytes(content)
        result = subprocess.run(
            ['bash', '-c', r'source "$1"; BOOTSTRAP_TMP=$2; validate_manager_pair; printf "%s\n" "$MANAGER_VERSION"',
             'validate-pair', str(INSTALLER), temporary], capture_output=True, check=False)
    if result.returncode or result.stdout != (tag[1:] + '\n').encode('ascii'):
        raise ValueError('Release target does not match a valid manager Bash/Python pair')
    return files


def write_assets(output, files):
    sums = ''.join(f'{hashlib.sha256(content).hexdigest()}  {name}\n' for name, content in files.items())
    output.mkdir(mode=0o700)  # Exclusive. Failure here leaves any existing output untouched.
    try:
        for name, content in files.items():
            path = output / name
            path.write_bytes(content)
            path.chmod(0o755 if name == 'telemt-web-manager.sh' else 0o644)
        sidecar = output / 'SHA256SUMS'
        sidecar.write_bytes(sums.encode('ascii'))
        sidecar.chmod(0o644)
    except BaseException:
        shutil.rmtree(output)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tag')
    parser.add_argument('commit')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--output', type=Path, help='create this directory with the three verified assets')
    mode.add_argument('--check-source', action='store_true', help='validate the candidate pair before the tag exists')
    args = parser.parse_args()
    try:
        files = read_pair(args.tag, args.commit, check_tag=not args.check_source)
        if args.output is not None:
            write_assets(args.output, files)
    except (OSError, ValueError) as error:
        parser.exit(1, f'ERROR: {error}\n')


if __name__ == '__main__':
    main()
