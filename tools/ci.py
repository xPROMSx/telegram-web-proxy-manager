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


def keep_log(log):
    saved = log.parent.parent / (log.parent.name + '-' + log.name)
    try:
        log.chmod(0o600)
        log.rename(saved)
    except OSError:
        return 'log unavailable'
    return f'log={saved}'


def failure(error):
    return f'exit={error.returncode}' if isinstance(error, subprocess.CalledProcessError) else 'could not start'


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
    stage = 'Docker info'
    try:
        info = subprocess.check_output(['docker', 'info', '--format', '{{.NCPU}} {{.MemTotal}}'],
                                       stderr=subprocess.DEVNULL)
        cpus, memory = map(int, info.split())
        workers = max(1, min(len(jobs), cpus - 4, (memory // 2**30 - 4) // 2))
        ca = os.getenv('SSL_CERT_FILE') or '/etc/ssl/certs/ca-certificates.crt'
        stage = 'Docker build'
        log = work / 'build.log'
        try:
            diagnostics = log.open('wb')
        except OSError:
            diagnostics = open(os.devnull, 'wb')
        with diagnostics:
            image = subprocess.check_output(['docker', 'build', '-q', '--secret', 'id=system_ca,src=' + ca,
                                             '-f', 'tests/ci_local.Dockerfile', '.'],
                                            cwd=source, text=True, stderr=diagnostics).strip()
        if any(job in SYSTEM for job in jobs):
            stage = 'KVM preflight'
            # KVM_CREATE_VM through the same Docker device mapping used by QEMU.
            subprocess.run(['docker', 'run', '--rm', '--network=none', '--device=/dev/kvm',
                            '--user=0', image, 'python3', '-c',
                            "import fcntl, os; fcntl.ioctl(os.open('/dev/kvm', os.O_RDWR), 0xae01, 0)"],
                           check=True, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError) as error:
        detail = keep_log(log) if stage == 'Docker build' and isinstance(error, subprocess.CalledProcessError) else ''
        print(f'FAIL preparation {stage} {failure(error)} {detail}'.rstrip(), flush=True)
        return None
    return source, entries, prepare, artifacts, workers, image


def run(jobs, work, sha, label, started):
    try:
        environment = prepare_run(jobs, work, sha)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f'FAIL preparation source ({type(error).__name__})', flush=True)
        environment = None
    if environment is None:
        print(f'{label} {sha} workers=0 prepared={time.monotonic()-started:.1f}s')
        for job in jobs:
            print(f'BLOCKED {job} 0.0s preparation', flush=True)
        print('Retry: python3 tools/ci.py', label)
        return False
    source, entries, prepare, artifacts, workers, image = environment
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
        print(f'RUN {job}', flush=True)
        log = work / (job + '.log')
        result = None
        errors = []
        operation = 'log creation failed'
        try:
            with log.open('wb') as output:
                operation = 'process start'
                result = subprocess.run(command, env=env, cwd=source, stdout=output, stderr=subprocess.STDOUT)
        except OSError:
            if result is None:
                return 'FAIL', time.monotonic() - start, operation
            errors.append('log close failed')
        duration = time.monotonic() - start
        if not result.returncode and not errors:
            return 'PASS', duration, ''

        # Only report stages observed in the log. Preserve it even if reading fails.
        stages = {f"RUN {entry['path']}": entry['path'] for entry in commands}
        stage = ''
        try:
            with log.open(errors='replace') as lines:
                for line in lines:
                    stage = stages.get(line.strip(), stage)
        except OSError:
            errors.append('log read failed')
        detail = f'at {stage} ' if stage else ''
        return 'FAIL', duration, ' '.join([f'{detail}exit={result.returncode}', *errors, keep_log(log)])

    # Only submit runnable jobs. A slow verifier must never occupy a second worker.
    order = ('provenance', *jobs) if prepare else jobs
    ready = [job for job in order if job not in consumers]
    results = {}
    running = {}
    cleaned = True

    def record(job, status, duration, detail):
        results[job] = status, duration
        print(f'{status} {job} {duration:.1f}s {detail}'.rstrip(), flush=True)

    try:
        with ThreadPoolExecutor(workers) as pool:
            while ready or running:
                while ready and len(running) < workers:
                    job = ready.pop(0)
                    running[pool.submit(execute, job)] = job
                done, _ = wait(running, return_when=FIRST_COMPLETED)
                for future in done:
                    job = running.pop(future)
                    record(job, *future.result())
                    if job != 'provenance':
                        continue
                    if results[job][0] == 'PASS':
                        # Prioritize long Uninstall and boot jobs over the short ARM CLI.
                        ready[:0] = [j for j in jobs if j in consumers and j != 'arm']
                        if 'arm' in consumers:
                            ready.append('arm')
                    else:
                        for blocked in consumers:
                            record(blocked, 'BLOCKED', 0, 'provenance')
    finally:
        if prepare:
            try:
                subprocess.run(['docker', 'run', '--rm', '--user=0', '--network=none', '-v', f'{artifacts}:/evidence',
                                image, 'chown', '-R', f'{os.getuid()}:{os.getgid()}', '/evidence'], check=True,
                               stderr=subprocess.DEVNULL)
            except (OSError, subprocess.CalledProcessError) as error:
                print(f'FAIL cleanup chown {failure(error)}', flush=True)
                cleaned = False
    print(f'{label} {sha} workers={workers} prepared={prepared:.1f}s')
    for job in order:
        status, duration = results[job]
        print(f'  {status} {job} {duration:.1f}s')
    retry = [job for job in jobs if results[job][0] != 'PASS']
    if retry:
        print('Retry: python3 tools/ci.py', *retry)
    return cleaned and not retry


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
    stage = 'temporary directory creation'
    try:
        with tempfile.TemporaryDirectory(prefix='twpm-ci-', dir=cache) as directory:
            stage = 'local execution'
            ok = run(jobs, Path(directory), sha, label, start)
            stage = f'cleanup directory {directory}'
    except (OSError, subprocess.CalledProcessError):
        print(f'FAIL {stage}', flush=True)
        ok = False
    print('PASS' if ok else 'FAIL', label, sha, f'total={time.monotonic()-start:.1f}s')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
