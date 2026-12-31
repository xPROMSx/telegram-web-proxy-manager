#!/usr/bin/env python3
"""Run the hosted suite commands on a trusted committed Linux checkout."""
import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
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


def prepare_run(jobs, work, sha):
    source = work / 'src'
    source.mkdir()
    tree = subprocess.check_output(['git', '-c', 'tar.umask=0022', 'archive', sha])
    subprocess.run(['tar', '-x', '-C', source], input=tree, check=True)
    ci_manifest.check(source)
    entries = json.loads((source / 'tests/suites.json').read_text())['entrypoints']
    prepare = [e for e in entries if e['job'] in jobs and e['path'] == PROVENANCE]
    artifacts = work / 'artifacts'
    artifacts.mkdir(mode=0o700)
    info = subprocess.check_output(['docker', 'info', '--format', '{{.NCPU}} {{.MemTotal}}'])
    cpus, memory = map(int, info.split())
    workers = max(1, min(len(jobs), cpus - 4, (memory // 2**30 - 4) // 2))
    ca = os.getenv('SSL_CERT_FILE') or '/etc/ssl/certs/ca-certificates.crt'
    image = subprocess.check_output(['docker', 'build', '-q', '--secret', 'id=system_ca,src=' + ca,
                                     '-f', 'tests/ci_local.Dockerfile', '.'],
                                    cwd=source, text=True, stderr=subprocess.PIPE).strip()
    if any(job in SYSTEM for job in jobs):
        # KVM_CREATE_VM through the same Docker device mapping used by QEMU.
        subprocess.run(['docker', 'run', '--rm', '--network=none', '--device=/dev/kvm',
                        '--user=0', image, 'python3', '-c',
                        "import fcntl, os; fcntl.ioctl(os.open('/dev/kvm', os.O_RDWR), 0xae01, 0)"], check=True)
    return source, entries, prepare, artifacts, workers, image


def run(jobs, work, sha, label, started):
    try:
        source, entries, prepare, artifacts, workers, image = prepare_run(jobs, work, sha)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f'{label} {sha} workers=0 prepared={time.monotonic()-started:.1f}s')
        for job in jobs:
            print(f'BLOCKED {job} 0.0s preparation ({type(error).__name__})')
        print('Retry: python3 tools/ci.py', label)
        return False
    prepared = time.monotonic() - started
    print(f'{label} {sha} workers={workers}', flush=True)
    consumers = {e['job'] for e in prepare}

    def execute(job):
        if job == 'provenance':
            commands = prepare[:1]
            evidence = artifacts
        else:
            evidence = artifacts if job in consumers else None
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
            try:
                result = subprocess.run(command, env=env, cwd=source, stdout=output, stderr=subprocess.STDOUT)
            except OSError:
                return 'FAIL', time.monotonic() - start, 'process start'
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
            return 'FAIL', duration, f'at {stage} exit={result.returncode} log={saved}'
        return 'PASS', duration, ''

    # Only submit runnable jobs. A slow verifier must never occupy a second worker.
    order = ('provenance', *jobs) if prepare else jobs
    ready = [job for job in order if job not in consumers]
    results = {}
    running = {}
    try:
        with ThreadPoolExecutor(workers) as pool:
            while ready or running:
                while ready and len(running) < workers:
                    job = ready.pop(0)
                    running[pool.submit(execute, job)] = job
                done, _ = wait(running, return_when=FIRST_COMPLETED)
                for future in done:
                    job = running.pop(future)
                    results[job] = future.result()
                    if job != 'provenance':
                        continue
                    if results[job][0] == 'PASS':
                        # Prioritize long Uninstall and boot jobs over the short ARM CLI.
                        ready[:0] = [j for j in jobs if j in consumers and j != 'arm']
                        if 'arm' in consumers:
                            ready.append('arm')
                    else:
                        for blocked in consumers:
                            results[blocked] = 'BLOCKED', 0, 'provenance'
    finally:
        if prepare:
            subprocess.run(['docker', 'run', '--rm', '--user=0', '--network=none', '-v', f'{artifacts}:/evidence',
                            image, 'chown', '-R', f'{os.getuid()}:{os.getgid()}', '/evidence'], check=True)
    print(f'{label} {sha} workers={workers} prepared={prepared:.1f}s')
    for job in order:
        status, duration, detail = results[job]
        print(f'{status} {job} {duration:.1f}s {detail}'.rstrip())
    retry = [job for job in jobs if results[job][0] != 'PASS']
    if retry:
        print('Retry: python3 tools/ci.py', *retry)
    return not retry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = {'fast': FAST, 'full': FULL}
    parser.add_argument('targets', nargs='+', choices=(*modes, *FULL))
    targets = tuple(dict.fromkeys(parser.parse_args().targets))
    if len(targets) > 1 and modes.keys() & set(targets):
        parser.error('choose one mode or individual jobs')
    jobs = modes.get(targets[0], targets)
    label = ' '.join(targets)
    os.chdir(ROOT)
    sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    if subprocess.check_output(['git', 'status', '--porcelain']):
        raise SystemExit('Commit changes first. Local CI runs the exact HEAD.')
    cache = Path.home() / '.cache'
    cache.mkdir(exist_ok=True)
    start = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix='twpm-ci-', dir=cache) as directory:
            ok = run(jobs, Path(directory), sha, label, start)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f'Local CI error ({type(error).__name__})', file=sys.stderr)
        ok = False
    print('PASS' if ok else 'FAIL', label, sha, f'total={time.monotonic()-start:.1f}s')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
