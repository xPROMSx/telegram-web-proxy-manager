#!/usr/bin/env python3
"""Run the hosted suite commands on a trusted committed Linux checkout."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import ci_manifest
from ci_plan import FAST, FULL_ONLY, SYSTEM

FULL = (*FULL_ONLY, *FAST)
PROVENANCE = 'tests/update_provenance.py'


def docker_suite(job, source, image, artifacts, commands):
    args = ['docker', 'run', '--rm', '--init', '--memory=2g', '-v', f'{source}:/src:ro']
    script = []
    if job == 'provenance':
        # The verifier requires root ownership of every ancestor in the container.
        script.append('sudo chown 0:0 /evidence')
        args += ['-v', f'{artifacts}:/evidence', '-e', 'TELEMT_UPDATE_ARTIFACTS=/evidence']
    elif job.startswith('uninstall_'):
        args += ['--cap-add=SYS_ADMIN', '--device-cgroup-rule=b 1:3 m']
        if artifacts:
            args += ['-v', f'{artifacts}:/evidence:ro', '-e', 'TELEMT_UPDATE_ARTIFACTS=/evidence']
    elif job == 'telemt':
        args += ['--cap-add=SYS_ADMIN', '--cap-add=NET_ADMIN']
        script.extend(['TELEMT_TEST_EVIDENCE_DIR=$(mktemp -d)', 'export TELEMT_TEST_EVIDENCE_DIR'])
    elif job == 'lifecycle':
        # The PTY fixture supplies controlled init facts for platform_preflight.
        args += ['--tmpfs=/run/systemd/system']
    for entry in commands:
        script += ['echo "RUN ' + entry['path'] + '"', entry['command']]
    return [*args, image, 'bash', '-Eeuo', 'pipefail', '-c', '\n'.join(script)]


def run(target, work, sha):
    source = work / 'src'
    source.mkdir()
    tree = subprocess.check_output(['git', '-c', 'tar.umask=0022', 'archive', sha])
    subprocess.run(['tar', '-x', '-C', source], input=tree, check=True)
    ci_manifest.check(source)
    entries = json.loads((source / 'tests/suites.json').read_text())['entrypoints']
    jobs = {'fast': FAST, 'full': FULL}.get(target, (target,))
    prepare = [e for e in entries if e['job'] in jobs and e['path'] == PROVENANCE]
    artifacts = work / 'artifacts'
    artifacts.mkdir(mode=0o700)
    info = subprocess.check_output(['docker', 'info', '--format', '{{.NCPU}} {{.MemTotal}}'])
    cpus, memory = map(int, info.split())
    workers = max(1, min(len(jobs), cpus - 4, (memory // 2**30 - 4) // 2))
    print(f'{target} {sha} workers={workers}', flush=True)
    started = time.monotonic()
    ca = os.getenv('SSL_CERT_FILE') or '/etc/ssl/certs/ca-certificates.crt'
    image = subprocess.check_output(['docker', 'build', '-q', '--secret', 'id=system_ca,src=' + ca,
                                     '-f', 'tests/ci_local.Dockerfile', '.'], cwd=source, text=True).strip()
    if any(job in SYSTEM for job in jobs):
        # KVM_CREATE_VM through the same Docker device mapping used by QEMU.
        subprocess.run(['docker', 'run', '--rm', '--network=none', '--device=/dev/kvm',
                        '--user=0', image, 'python3', '-c',
                        "import fcntl, os; fcntl.ioctl(os.open('/dev/kvm', os.O_RDWR), 0xae01, 0)"], check=True)
    print(f'Prepared {time.monotonic()-started:.1f}s', flush=True)

    def execute(job):
        if job == 'provenance':
            commands = prepare[:1]
            evidence = artifacts
        else:
            evidence = artifacts if any(e['job'] == job for e in prepare) else None
            if evidence and not verified.result():
                print(f'BLOCKED {job} (provenance)', flush=True)
                return False
            commands = [e for e in entries if e['job'] == job and e['path'] != PROVENANCE]
        assert commands, job
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
        if job in SYSTEM or job == 'arm':
            # These are Docker controllers. Never expose the host socket to a test container.
            env.update(TELEMT_UPDATE_BOOT_DIR=str(work / job), TELEMT_UPDATE_ARTIFACTS=str(artifacts))
            command = ['bash', '-Eeuo', 'pipefail', '-c', '\n'.join(e['command'] for e in commands)]
        else:
            command = docker_suite(job, source, image, evidence, commands)
        start = time.monotonic()
        print('RUN', job, flush=True)
        log = work / (job + '.log')
        with log.open('wb') as output:
            result = subprocess.run(command, env=env, cwd=source, stdout=output, stderr=subprocess.STDOUT)
        duration = time.monotonic() - start
        if result.returncode:
            # Keep raw diagnostics private. Remove guest disks and keys even on failure.
            saved = work.parent / (work.name + '-' + log.name)
            log.chmod(0o600)
            log.rename(saved)
            with saved.open(errors='replace') as lines:
                stages = {f"RUN {entry['path']}": entry['path'] for entry in commands}
                stage = next(iter(stages.values())) if len(stages) == 1 else 'container setup'
                for line in lines:
                    stage = stages.get(line.strip(), stage)
            print(f'FAIL {job} {duration:.1f}s at {stage} exit={result.returncode} log={saved}', flush=True)
            return False
        print(f'PASS {job} {duration:.1f}s', flush=True)
        return True

    try:
        with ThreadPoolExecutor(workers) as pool:
            if prepare:
                verified = pool.submit(execute, 'provenance')
            results = list(pool.map(execute, jobs))
    finally:
        if prepare:
            subprocess.run(['docker', 'run', '--rm', '--user=0', '--network=none', '-v', f'{artifacts}:/evidence',
                            image, 'chown', '-R', f'{os.getuid()}:{os.getgid()}', '/evidence'], check=True)
    return all(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', choices=('fast', 'full', *FULL))
    target = parser.parse_args().target
    os.chdir(ROOT)
    sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    if subprocess.check_output(['git', 'status', '--porcelain']):
        raise SystemExit('Commit changes first. Local CI runs the exact HEAD.')
    cache = Path.home() / '.cache'
    cache.mkdir(exist_ok=True)
    start = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix='twpm-ci-', dir=cache) as directory:
            ok = run(target, Path(directory), sha)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f'BLOCKED {target} {sha} ({error})', file=sys.stderr)
        return 1
    print('PASS' if ok else 'FAIL', target, sha, f'{time.monotonic()-start:.1f}s')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
