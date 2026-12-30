#!/usr/bin/env python3
"""Disposable offline QEMU guest: real systemd, official ELF, WEB, Nginx/TLS.

Only GitHub transport is replayed from the already verified official download;
no service/process/namespace/journal/cgroup/filesystem operation is mocked.
"""
import copy
import faulthandler
import importlib.util
import json
import os
from pathlib import Path
import platform
import pwd
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
import traceback

MANAGER=Path('/opt/telemt-web-manager')
ARTIFACTS=Path('/mnt/evidence')
spec=importlib.util.spec_from_file_location('boot_safety',MANAGER/'lib/safety.py')
s=importlib.util.module_from_spec(spec); sys.modules[spec.name]=s; spec.loader.exec_module(s)
layout=s.UpdateLayout(); PHASE=Path('/root/twm-boot-phase.json')
HOST='proxy.example.com'
faulthandler.dump_traceback_later(120,repeat=True)  # Stack locations only; no exception values or locals.


def foreign_fixture_state():
    # Test-only, named unhooked fixtures. Production never fingerprints foreign
    # host state; retain this independent assertion against accidental flushing.
    return [s.update_run(command).decode() for command in (
        ['nft','list','table','inet','twm_foreign_fixture'],
        ['iptables','-S','TWM_FOREIGN_FIXTURE'],['ip6tables','-S','TWM_FOREIGN_FIXTURE'])]


def bash(function, secret=None):
    code='source "$1"; DOMAIN=proxy.example.com PUBLIC_IP=203.0.113.10; '+function
    return subprocess.check_output(['bash','-c',code,'twm-guest',str(MANAGER/'telemt-web-manager.sh')],
                                   input=secret.encode()+b'\n' if secret else None)


def setup():
    assert Path('/proc/1/comm').read_text().strip()=='systemd'
    s.update_run(['useradd','--system','--user-group','--home-dir','/var/lib/telemt','--no-create-home',
                  '--shell','/usr/sbin/nologin','telemt'])
    account=pwd.getpwnam('telemt'); uid,gid=account.pw_uid,account.pw_gid
    print('TWM_SETUP_ACCOUNT_OK',flush=True)
    # Foreign chains have no hooks/jumps and cannot affect the fixture traffic.
    # The enabled test-only unit recreates identical state BEFORE recovery on
    # every boot, as an existing host firewall service would.
    firewall=Path('/opt/twm-foreign-firewall.py')
    s.update_write(firewall,b'''import subprocess
commands=[['nft','add','table','inet','twm_foreign_fixture'],
['nft','add','chain','inet','twm_foreign_fixture','unrelated'],
['nft','add','rule','inet','twm_foreign_fixture','unrelated','counter','return']]
for family in ('iptables','ip6tables'):
    commands.extend([[family,'-N','TWM_FOREIGN_FIXTURE'],[family,'-A','TWM_FOREIGN_FIXTURE','-j','RETURN']])
for command in commands: subprocess.run(command,check=True)
''',0o644)
    s.update_write(Path('/etc/systemd/system/twm-foreign-firewall.service'),b'''[Unit]
Before=telemt-web-manager-recovery.service telemt.service
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /opt/twm-foreign-firewall.py
RemainAfterExit=yes
[Install]
WantedBy=multi-user.target
''',0o644)
    s.update_run(['systemctl','daemon-reload'])
    s.update_run(['systemctl','enable','--now','twm-foreign-firewall.service'])
    s.update_write_json(Path('/root/twm-foreign-expected.json'),foreign_fixture_state())
    for path in (layout.config.parent,layout.data,layout.data/'state',layout.data/'public',layout.state,layout.backups):
        path.mkdir(mode=0o700)
        path.chmod(0o700 if path in (layout.state,layout.backups) else 0o750)
        os.chown(path,uid if path==layout.data/'state' else 0,0 if path in (layout.state,layout.backups) else gid)
    secret=secrets.token_hex(16)
    sys.path.insert(0,str(ROOT/'tests'))
    from legacy_site_fixture import legacy_config
    s.update_write(layout.config,legacy_config(bash('read -r token; generate_config "$token"',secret)),0o640); os.chown(layout.config,0,gid)
    s.update_write(layout.data/'public/index.html',
                   b'<!doctype html><html lang="en"><meta charset="utf-8"><title>Welcome</title><h1>Welcome</h1></html>\n',0o440)
    os.chown(layout.data/'public/index.html',0,gid)
    s.update_copy_stream(ARTIFACTS/'baseline',layout.binary,0o755)
    assert s.update_hash(layout.binary)['sha256']==s.REVIEWED_BASELINES['3.5.12'][1]['x86_64'][1]
    s.update_write(layout.path('/etc/systemd/system/telemt.service'),bash('generate_unit'),0o644)
    cert_root=Path('/etc/letsencrypt'); cert_root.mkdir(mode=0o755,exist_ok=True)
    for directory in (cert_root/'archive'/HOST,cert_root/'live'/HOST,cert_root/'renewal',cert_root/'renewal-hooks/deploy'):
        directory.mkdir(mode=0o755,parents=True,exist_ok=True)
    archive=cert_root/'archive'/HOST
    s.update_run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','30','-subj','/CN='+HOST,
                  '-addext','subjectAltName=DNS:'+HOST,'-keyout',str(archive/'privkey1.pem'),'-out',str(archive/'cert1.pem')],timeout=90)
    (archive/'privkey1.pem').chmod(0o600)
    for part in ('cert','chain','fullchain','privkey'):
        if part in ('chain','fullchain'): shutil.copyfile(archive/'cert1.pem',archive/(part+'1.pem'))
        (cert_root/'live'/HOST/(part+'.pem')).symlink_to('../../archive/'+HOST+'/'+part+'1.pem')
    trust=Path('/usr/local/share/ca-certificates/twm-boot-fixture.crt'); shutil.copyfile(archive/'cert1.pem',trust)
    s.update_run(['update-ca-certificates'],timeout=60)
    renewal='version = 2.9.0\narchive_dir = '+str(archive)+'\n'
    for part in ('cert','chain','fullchain','privkey'): renewal+=part+' = '+str(cert_root/'live'/HOST/(part+'.pem'))+'\n'
    renewal+='[renewalparams]\nauthenticator = standalone\nserver = https://acme.invalid/directory\n'
    s.update_write(cert_root/'renewal'/(HOST+'.conf'),renewal.encode(),0o644)
    s.update_write(cert_root/'renewal-hooks/deploy/telemt-web-manager',bash('generate_renewal_hook'),0o755)
    nginx=Path('/etc/nginx')
    s.update_write(Path('/root/ubuntu-nginx.conf'),(nginx/'nginx.conf').read_bytes())
    s.update_write(nginx/'nginx.conf',b'load_module /usr/lib/nginx/modules/ngx_stream_module.so;\npid /run/nginx.pid;\nevents { worker_connections 1024; }\nstream { include twm-stream.conf; }\nhttp { include conf.d/*.conf; }\n',0o644)
    if 'VERSION_ID="26.04"' in Path('/etc/os-release').read_text():
        unit=Path('/lib/systemd/system/nginx.service')
        exec_line=next((line.split('=',1)[1] for line in unit.read_text().splitlines()
                        if line.startswith('ExecStart=')),None)
        assert exec_line and exec_line.startswith('/usr/sbin/nginx') and ' -c ' not in exec_line and ' -p ' not in exec_line
        override=Path('/etc/systemd/system/nginx.service.d/zz-twm-standard-conf.conf')
        override.parent.mkdir(mode=0o755,parents=True,exist_ok=True)
        s.update_write(override,('[Service]\nExecStart=\nExecStart='+exec_line+
                                 ' -c /etc/nginx/nginx.conf\n').encode(),0o644)
    s.update_write(nginx/'twm-stream.conf',(ROOT/'tests/fixtures/nginx/stream.conf').read_bytes(),0o644)
    plan_path=Path('/root/nginx-plan.json'); s.nginx_plan(nginx,HOST,plan_path)
    plan=s.update_json(plan_path.read_bytes())
    for edit in plan['edits']: s.update_write(Path(edit['path']),edit['content'].encode(),0o644)
    with Path('/etc/hosts').open('a') as output: output.write('\n127.0.0.1 '+HOST+'\n')
    manifest=dict(schema=1,domain=HOST,public_ip='203.0.113.10',
        unit_sha256=s.update_hash(layout.path('/etc/systemd/system/telemt.service'))['sha256'],
        nginx_sha256=s.update_hash(nginx/'conf.d/telemt-web-manager.conf')['sha256'],acme_webroot='')
    s.update_write_json(layout.state/'manifest.json',manifest)
    s.update_write_json(layout.state/'certificate.json',dict(schema=1,domain=HOST,cert_name=HOST,renewal_kind='standalone',acme_webroot=''))
    link='tg://webproxy?server='+HOST+'&secret=dd'+secret
    s.update_write(layout.state/'web-link.txt',link.encode()+b'\n')
    print('TWM_SETUP_DAEMON_RELOAD_BEGIN',flush=True)
    s.update_run(['systemctl','daemon-reload'])
    print('TWM_SETUP_NGINX_RESTART_BEGIN',flush=True)
    s.update_run(['systemctl','restart','nginx'],timeout=90)
    print('TWM_SETUP_NGINX_RESTART_OK',flush=True)
    nginx_pid=int(s.update_run(['systemctl','show','nginx.service','-p','MainPID','--value']).decode().strip())
    nginx_title=Path('/proc/'+str(nginx_pid)+'/cmdline').read_bytes().split(b'\0',1)[0].decode()
    if 'VERSION_ID="26.04"' in Path('/etc/os-release').read_text():
        assert nginx_title.endswith(' -c /etc/nginx/nginx.conf'), 'real Nginx master lacks the exact standard -c path'
    else:
        assert ' -c ' not in nginx_title, 'Stock package must retain stock no -c launch'
    assert bash('nginx_runtime_identity && printf ok')==b'ok', 'production Nginx runtime identity rejected the real master/listener'
    print('TWM_REAL_NGINX_IDENTITY_OK '+nginx_title,flush=True)
    s.update_run(['systemctl','enable','--now','telemt.service'],timeout=100)
    print('TWM_SETUP_SERVICE_STARTED',flush=True)
    engine=s.UpdateEngine(); old=engine.local_receipt(allow_legacy=True)
    deadline=time.monotonic()+90
    while True:
        try: engine.systemd.identity(old); engine.systemd.path_health(); break
        except (ValueError,s.UpdateCommandFailed):
            assert time.monotonic()<deadline; time.sleep(.2)
    # Real independent state, quota and full snapshot inputs.
    s.update_run(['systemctl','stop','telemt.service'],timeout=190); engine.systemd.quiet()
    print('TWM_SETUP_OLD_HEALTH_AND_GRACEFUL_STOP_OK',flush=True)
    quota=layout.data/'state/telemt.limit.json'
    assert s.update_quota_read(quota,uid)==dict(last_reset_epoch_secs=0,users={})
    print('TWM_EMPTY_QUOTA_BASELINE_OK actual graceful-stop state; no synthetic user',flush=True)
    s.update_run(['systemctl','start','telemt.service'],timeout=100)
    return engine


class RecordedHTTP:
    def __init__(self,directory='x86_64'): self.directory=directory
    def download(self,url,path,size,digest):
        frozen=s.update_json((ARTIFACTS/self.directory/'frozen.json').read_bytes())
        item=next((key for key in ('asset','checksum_asset') if frozen[key]['url']==url),None)
        assert item and frozen[item]['size']==size and frozen[item]['sha256']==digest
        source=ARTIFACTS/self.directory/('archive.tar.gz' if item=='asset' else 'archive.sha256')
        assert s.update_hash(source)==dict(sha256=digest,size=size)
        s.update_copy_stream(source,path)


class RecordedReleases(s.UpdateReleases):
    def __init__(self,directory='x86_64'):
        self.directory=directory; super().__init__(RecordedHTTP(directory))
        self.record=s.update_json((ARTIFACTS/self.directory/'frozen.json').read_bytes())
    def latest(self): return dict(self.record['release'],version=self.record['installed_version'])
    def freeze(self,release,arch): assert arch=='x86_64'; return copy.deepcopy(self.record)
    def recheck(self,record,require_latest=True):
        assert record==self.record==s.update_json((ARTIFACTS/self.directory/'frozen.json').read_bytes())


def assert_running(version):
    engine=s.UpdateEngine(); receipt=engine.local_receipt(); assert receipt['installed_version']==version
    engine.systemd.identity(receipt); engine.systemd.path_health(); s.update_service_gate(layout)
    engine.systemd.journal(engine.systemd.identity(receipt)['invocation'])
    assert foreign_fixture_state()==s.update_json(s.update_read(Path('/root/twm-foreign-expected.json')))
    return engine


def measured_update(engine,case):
    upgrade=case=='upgrade'
    origin,target=('3.5.16',s.BASELINE_VERSION) if upgrade else ('3.5.12','3.5.13')
    assert engine.local_receipt(allow_legacy=True)['installed_version']==origin
    # Observe the production controller. Ready means the first verified process
    # and listener after each stop, not an external client availability sample.
    stops=[]; ready=[]
    class TimedSystemd(s.UpdateSystemd):
        def stop(self,candidate=False):
            stops.append(time.monotonic())
            super().stop(candidate)
        def identity(self,receipt):
            process=super().identity(receipt)
            if len(ready)<len(stops):
                assert receipt['installed_version']==target
                ready.append((time.monotonic(),process['invocation']))
            return process

    engine.systemd=TimedSystemd(layout)
    engine.releases=RecordedReleases('fresh-x86_64' if upgrade else 'x86_64')
    with s.update_exclusive_lock(layout,inherit=False):
        start=time.monotonic()
        engine.update()
        end=time.monotonic()
    stop,restart=stops
    (active,first),(running,second)=ready
    verified=assert_running(target)
    assert first!=second and second==verified.systemd.show()['InvocationID']
    journal=engine.journal.read()
    assert journal['phase']=='COMMITTED' and journal['normalized']
    print(f'TWM_UPDATE_TIMING {case} {origin} -> {target} seconds total={end-start:.3f} prepare={stop-start:.3f} '
          f'stop_to_ready={active-stop:.3f} first_checks={restart-active:.3f} restart_to_ready={running-restart:.3f} '
          f'final_checks_and_commit={end-running:.3f}',flush=True)
    return journal


def equal_update(engine):
    engine.releases=RecordedReleases('fresh-x86_64')
    receipt=engine.local_receipt()
    process=engine.systemd.identity(receipt)
    engine.update()
    assert receipt==engine.local_receipt() and process==engine.systemd.identity(receipt)


def arm_terminal_housekeeping(engine):
    journal=engine.journal.read(); assert journal['phase'] in s.UPDATE_TERMINAL
    backup=layout.backup(journal['transaction_id']); path=backup/'precheck'
    assert not os.path.lexists(path)
    canary=Path('/root/twm-terminal-cleanup-canary')
    s.update_write(canary,b'cleanup must never follow this fixture link')
    path.symlink_to(canary); s.update_fsync(backup)
    # Known disposable evidence is deliberately unsafe to traverse. This faults
    # real finish_* persistently, without touching authoritative BIN/DATA/receipt.
    journal.update(normalized=False,error=None); engine.journal.publish()
    s.update_write(layout.data/'terminal-authority-canary',b'authoritative DATA must survive cleanup failure')
    return s.update_generation(layout)


def assert_terminal_housekeeping_boot(version,authority,terminal):
    engine=assert_running(version); journal=engine.journal.read()
    deadline=time.monotonic()+15
    while journal['error']!='cleanup-failed':
        assert time.monotonic()<deadline, 'terminal cleanup failure was not durably recorded'
        time.sleep(.1); journal=engine.journal.read()
    assert journal['phase']==terminal and journal['error']=='cleanup-failed' and not journal['normalized']
    assert s.update_generation(layout)==authority
    canary=layout.data/'terminal-authority-canary'
    assert s.update_read(canary)==b'authoritative DATA must survive cleanup failure'
    status=s.update_run(['systemctl','show','telemt-web-manager-recovery.service','-pActiveState','-pResult']).decode()
    assert 'ActiveState=active' in status and 'Result=success' in status
    before=s.update_hash(layout.binary); marker=s.update_read(layout.data/'.telemt-web-manager-generation.json')
    refused=subprocess.run(['bash',str(MANAGER/'telemt-web-manager.sh'),'--repair'],capture_output=True,timeout=120)
    assert refused.returncode!=0 and b'tg://' not in refused.stdout+refused.stderr
    assert s.update_hash(layout.binary)==before and s.update_generation(layout)==authority
    assert s.update_read(layout.data/'.telemt-web-manager-generation.json')==marker
    assert s.update_read(canary)==b'authoritative DATA must survive cleanup failure'
    engine.systemd.identity(authority)
    path=layout.backup(journal['transaction_id'])/'precheck'; assert path.is_symlink()
    assert s.update_read(Path('/root/twm-terminal-cleanup-canary'))==b'cleanup must never follow this fixture link'
    path.unlink(); s.update_fsync(path.parent)
    engine.recover(); repaired=engine.journal.read()
    assert repaired['normalized'] and repaired['error'] is None
    print('TWM_TERMINAL_HOUSEKEEPING_BOOT_OK '+terminal+': authoritative service active; persistent cleanup pending; normal CLI mutation refused; safe cleanup retry',flush=True)
    return engine



def fresh_baseline_acceptance():
    """After every historical recovery assertion, reuse this disposable guest
    for a genuine Fresh Install. Only DNS/GitHub transports are fixture adapters.
    Keep the independently trusted local lineage and normal Nginx router.
    """
    nginx=Path('/etc/nginx'); plan=Path('/root/fresh-removal-plan.json')
    s.nginx_plan(nginx,HOST,plan,uninstall=True)
    s.update_run(['systemctl','disable','--now','telemt.service'])
    s.update_run(['systemctl','disable','--now','telemt-web-manager-recovery.service'])
    s.update_remove_gate(layout)
    for edit in s.update_json(plan.read_bytes())['edits']:
        path=Path(edit['path'])
        if edit['content'] is None: path.unlink()
        else: s.update_write(path,edit['content'].encode(),0o644)
    layout.path('/etc/systemd/system/telemt.service').unlink()
    layout.binary.unlink()
    # These roots were created only by setup() in this disposable QEMU guest.
    for path in (layout.config.parent,layout.data): shutil.rmtree(path)
    for path in layout.state.iterdir():
        if path.name!='certificate.json': path.unlink()
    s.update_run(['userdel','telemt'])
    s.update_run(['groupdel','telemt'],accepted=(0,6))
    s.update_run(['systemctl','daemon-reload'])
    s.update_run(['systemctl','restart','nginx'])
    sys.path.insert(0,str(ROOT/'tests'))
    from legacy_site_fixture import add_extensions
    add_extensions(nginx)
    s.update_run(['systemctl','reload','nginx'])
    source=ARTIFACTS/'fresh-x86_64/candidate'
    assert s.update_hash(source)['sha256']==s.BASELINE_HASHES['x86_64'][1]
    code='''source "$1"
DOMAIN=proxy.example.com PUBLIC_IP=203.0.113.10
CANDIDATE_SOURCE=$2
TMP=$(mktemp -d)
trap cleanup EXIT
# GitHub bytes/tag/checksum were independently verified before this offline VM.
download_candidate() { CANDIDATE="$TMP/candidate"; cp "$CANDIDATE_SOURCE" "$CANDIDATE"; chmod 0755 "$CANDIDATE"; }
# The function receives no args; bind only this already verified fixture path.
dns_preflight() { helper domain "$DOMAIN"; helper ipv4 "$PUBLIC_IP"; }
take_lock
MENU_ACTION=${3:-0} INCOMING_IPV6=${4:-0}
install_manager
check_manager
'''
    manager=str(MANAGER/'telemt-web-manager.sh')
    def cli(command, timeout, answer=None):
        # Keep raw output private. Report only fixed categories from the manager.
        try:
            s.update_run(['bash','-c','exec "$@" >/root/fresh-install-private.log 2>&1',
                          'private-log',*command],timeout=timeout,input_data=answer)
        except s.UpdateCommandFailed:
            raw=s.update_read(Path('/root/fresh-install-private.log'),s.UPDATE_CHUNK)
            for message in re.findall(r"\b(?:ui_)?die '([^'\n]+)'",Path(manager).read_text()):
                if message.encode() in raw:
                    print('TWM_FRESH_FAILURE_CATEGORY '+message,flush=True)
            # Only report source line numbers for fixed safety reasons.
            for number,line in enumerate((MANAGER/'lib/safety.py').read_text().splitlines(),1):
                if any(('Safety validation failed ('+message+')').encode() in raw
                       for message in re.findall(r"['\"]([A-Za-z][A-Za-z /_-]+)['\"]",line)):
                    print('TWM_SAFETY_SITE safety.py:'+str(number),flush=True)
            for location in re.findall(rb"Safety validation failed \(([a-z_]+:[0-9]+)\)",raw):
                print('TWM_SAFETY_SITE '+location.decode(),flush=True)
            raise

    def verify_link():
        from web_link_fixture import terminal
        result,screen=terminal(['bash',manager],b'1\n5\n')
        assert result==0 and screen.count(s.update_read(layout.state/'web-link.txt').strip())==1

    install=['bash','-c',code,'fresh-guest',manager,str(source)]
    if 'VERSION_ID="24.04"' in Path('/etc/os-release').read_text():
        # Use the real published pair and the same bootstrap transaction for both
        # installations. Only release discovery and transport are offline.
        def bootstrap(directory,version):
            cli(['bash','-c','''source "$1"
resolve_manager_repository() { :; }
resolve_manager_release() { MANAGER_TAG=$tag; }
download_manager_pair() {
    cp "$pair/telemt-web-manager.sh" "$pair/lib/safety.py" "$BOOTSTRAP_TMP/"
}
pair=$2 tag=v$3
if [[ $tag == v2.0.0 ]]; then bootstrap_main --no-start --version "$tag"; else bootstrap_main --no-start; fi
''','offline',str(ROOT/'install.sh'),str(directory),version],60)
        bootstrap('/root/previous','2.0.0')
        cli([*install[:-1],str(ARTIFACTS/'previous/candidate')],900)
        # The published pair ran its own Check above. Candidate route_health
        # requires the matching candidate shell after the atomic pair swap.
        previous=s.UpdateEngine()
        assert previous.local_receipt()['manager_version']=='2.0.0'
        controls=previous.immutable()
        canary=layout.data/'upgrade-canary'
        s.update_write(canary,b'preserved')
        records=[layout.binary,layout.receipt,layout.generation,layout.journal,canary]
        hashes=[s.update_hash(path) for path in records]
        process=previous.systemd.identity(previous.local_receipt())
        bootstrap(ROOT,s.UPDATE_MANAGER_VERSION)
        previous=assert_running('3.5.16')
        assert [s.update_hash(path) for path in records]==hashes and previous.immutable()==controls
        assert process==previous.systemd.identity(previous.local_receipt())
        cli(['telegram-web-proxy-manager','--check'],240)
        measured_update(previous,'upgrade')
        assert previous.immutable()==controls and s.update_read(canary)==b'preserved'
        equal_update(previous)
        verify_link()
        cli([manager,'--uninstall','--confirm-uninstall'],180)
        print('TWM_UPGRADE_OK published 2.0.0, manager only, then Telemt Update and equal Update',flush=True)
    cli(install,900)
    verify_link()
    receipt=s.UpdateReceipt.read(layout.receipt)
    assert receipt['installed_version']=='3.5.18' and receipt['origin']=='reviewed-baseline'
    engine=s.UpdateEngine(); engine.ownership(); engine.systemd.identity(receipt); engine.systemd.path_health()
    keepalive=subprocess.run(['python3',str(ROOT/'tests/nginx_keepalive_fixture.py'),str(layout.config),s.SITE_ROOT],
                             capture_output=True,timeout=120)
    assert keepalive.returncode==0,'real Fresh Telemt HTTPS/keepalive fixture failed'
    for line in keepalive.stdout.decode().splitlines(): print('TWM_REAL_KEEPALIVE '+line,flush=True)
    # Real new-mode candidate isolation, including two process lifetimes and
    # quota readback. Historical 3.5.12 -> 3.5.13 activation remains unchanged.
    s.update_private_directory(layout.stash)
    private=layout.stash/'.fresh-http-isolation'; private.mkdir(mode=0o700)
    engine.isolation.run(engine.isolation.prepare(private/'precheck',layout.binary),'3.5.18')
    probe=engine.isolation.prepare(private/'root',layout.binary)
    engine.isolation.run(probe,'3.5.18',rehearsal=True)
    engine.discard_private(private)
    print('TWM_FRESH_HTTP_ISOLATION_OK official 3.5.18, immutable TOML/site, private origin, WEB/restart/quota',flush=True)
    before=engine.immutable()
    preserved=(layout.binary,layout.receipt,layout.journal,layout.generation,
               layout.data/'.telemt-web-manager-generation.json',
               *(Path(s.SITE_ROOT)/name for name in sorted(p.name for p in Path(s.SITE_ROOT).iterdir())))
    identities={path:s.update_hash(path) for path in preserved}
    s.update_run(['bash','-c','source "$1"; TMP=$(mktemp -d); trap cleanup EXIT; take_lock; install_manager',
                  'fresh-idempotence',str(MANAGER/'telemt-web-manager.sh')],timeout=300)
    assert engine.immutable()==before
    assert {path:s.update_hash(path) for path in preserved}==identities
    equal_update(engine)
    assert engine.immutable()==before and {path:s.update_hash(path) for path in preserved}==identities
    print('TWM_FRESH_3518_OK actual Install/state/systemd/WEB/Check/idempotent rerun, equal Update preserved process',flush=True)

    # Return the disposable guest to its package HTTP profile. Convert only
    # the locally trusted test lineage to a webroot fixture (offline ACME).
    uninstall=['bash',str(MANAGER/'telemt-web-manager.sh'),'--uninstall','--confirm-uninstall']
    cli(uninstall,180)
    print('TWM_STREAM_UNINSTALL_OK',flush=True)
    for name in ('stream-sni.d','stream-upstreams.d'):
        (nginx/name).rmdir()
    s.update_write(nginx/'nginx.conf',Path('/root/ubuntu-nginx.conf').read_bytes(),0o644)
    s.update_run(['systemctl','restart','nginx'],timeout=90)
    assert not s.update_run(['ss','-H','-ltn','sport = :443'])
    acme=Path('/var/lib/telemt-web-manager-acme')
    for path in (acme,acme/'.well-known',acme/'.well-known/acme-challenge'):
        path.mkdir()
        path.chmod(0o755)
    # Offline guest DNS is a fixture. Exercise both installed profiles across the matrix.
    dual = 'VERSION_ID="26.04"' in Path('/etc/os-release').read_text()
    s.update_write(acme/'.telemt-web-manager',s.acme_marker(HOST,dual).encode(),0o644)
    s.acme_plan(nginx,HOST,plan,acme,ipv6=dual)
    for edit in s.update_json(plan.read_bytes())['edits']:
        s.update_write(Path(edit['path']),edit['content'].encode(),0o644)
    cert=Path('/etc/letsencrypt')
    renewal=cert/'renewal'/(HOST+'.conf')
    s.update_write(renewal,renewal.read_text().replace('standalone',f'webroot\nwebroot_path = {acme},').encode(),0o644)
    s.certificate_record_stage(layout.state/'certificate.json',HOST,cert,acme,nginx)
    hook=cert/'renewal-hooks/deploy/telemt-web-manager'
    s.update_run([str(hook)])
    bash(f'INCOMING_IPV6={int(dual)} acme_probe')
    s.update_run(['systemctl','stop','nginx'])
    sites=nginx/'sites-enabled'
    local=sites/'local.conf'
    s.update_write(local,b'server { listen 127.0.0.1:18081; server_name *.example.net; return 200 local; }',0o644)
    assert not s.update_run(['ss','-H','-ltn','sport = :18081'])
    originals={path:path.read_bytes() for path in (sites/'default',local,hook,s.nginx_http_file(nginx,True))}
    with socket.socket() as neighbor:
        # SNI just closed real TLS connections. Reuse TIME_WAIT, never
        # a live listener (Uninstall must already have closed the socket).
        neighbor.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        neighbor.bind(('127.0.0.1',7444))
        neighbor.listen()
        # Answer only the stopped-service prompt in the existing Fresh harness.
        cli([*install,'1',str(int(dual))],600,b'y\n')
        verify_link()
        if dual:
            reply=s.update_run(['curl','--noproxy','*','-fsS','--max-time','5',
                                '--resolve',HOST+':443:[::1]','https://'+HOST+'/'])
            assert reply==(Path(s.SITE_ROOT)/'index.html').read_bytes()
        assert s.decoy_origin_port(s.read_config(layout.config)['web']['vhosts'][0]['decoy'])==18082
        direct=s.UpdateEngine()
        web=s.nginx_http_file(nginx)
        original=web.read_bytes()
        if b'http2 on;' in original:
            # Simulate an Nginx upgrade with the previous exact TWPM template.
            # Swapping valid variants without its matching manifest must fail.
            manifest=layout.state/'manifest.json'
            saved=manifest.read_bytes()
            legacy=s.render_vhost(HOST,site_digest=s.site_identity(Path(s.SITE_ROOT)),site_port=18082,direct=True,ipv6=dual)
            s.update_write(web,legacy.encode(),0o644)
            refused=subprocess.run(['bash',manager,'--check'],capture_output=True,timeout=240)
            assert refused.returncode and b'Nginx connection differs' in refused.stderr
            try: direct.ownership()
            except s.SafetyRefusal: pass
            else: raise AssertionError('Update accepted a different vhost hash')
            s.update_write_json(manifest,s.update_json(saved) | {'nginx_sha256':s.update_hash(web)['sha256']})
            s.update_run(['nginx','-t'])
            s.update_run(['systemctl','reload','nginx'])
            cli(['bash',manager,'--check'],240)
            direct.ownership()
            assert web.read_text()==legacy
            s.update_write(web,original,0o644)
            s.update_write(manifest,saved)
            print('TWM_PREVIOUS_HTTP2_TEMPLATE_OK Check and Update ownership after simulated upgrade',flush=True)
        # Add a later implicit TLS site and another loopback-only wildcard.
        crt,key='/root/other.crt','/root/other.key'
        s.update_run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','2',
                      '-subj','/CN=other.example.com','-addext',
                      'subjectAltName=DNS:other.example.com,DNS:unknown.example.com','-keyout',key,'-out',crt])
        late=sites/'zzz-other.conf'
        s.update_write(late,(
            'server { listen 127.0.0.1:8080; server_name *.example.net; return 200 local; }\n'
            'server { listen 443 ssl; server_name other.example.com; '
            f'ssl_certificate {crt}; ssl_certificate_key {key}; return 200 neighbor; }}\n').encode(),0o644)
        originals[late]=late.read_bytes()
        s.update_run(['nginx','-t'])
        s.update_run(['systemctl','reload','nginx'])
        def neighbor_reply(name):
            return s.update_run(['curl','--noproxy','*','-fsS','--max-time','4','--cacert',crt,
                                 '--resolve',name+':443:127.0.0.1','https://'+name+'/'])
        direct.ownership()
        before=direct.immutable()
        assert 'nginx-map' not in before and 'nginx-acme-vhost' in before
        cli(['bash',manager,'--check'],240)
        assert before==direct.immutable() and neighbor_reply('other.example.com')==b'neighbor'
        cli(['bash',manager,'--repair'],240)
        equal_update(direct)
        cli(['bash',manager,'--install'],300)
        assert before==direct.immutable()
        assert all(p.read_bytes()==raw for p,raw in originals.items())
        verify_link()
        cli(uninstall,180)
        assert all(p.read_bytes()==raw for p,raw in originals.items())
        for name in ('other.example.com','unknown.example.com'):
            assert neighbor_reply(name)==b'neighbor'
        s.certificate_record_check(layout.state,HOST,cert,acme,nginx)
        bash(f'INCOMING_IPV6={int(dual)} acme_probe')
        assert neighbor.getsockname()[1]==7444
    print('TWM_DIRECT_HTTPS_OK real Nginx start, 18082, busy 7444, Telemt, Check, Repair, equal Update, Uninstall, later TLS default and HTTP-01',flush=True)


def main():
    global ROOT
    ROOT=Path('/mnt/source')
    release=platform.freedesktop_os_release()
    kernel=platform.release()
    print('TWM_REAL_BOOT',release['ID'],release['VERSION_ID'],kernel.split('-')[-1],platform.machine(),
          'PID1='+Path('/proc/1/comm').read_text().strip(),kernel,flush=True)
    bash('preflight --install')
    if not PHASE.exists():
        # Reuse the private-port fixture on each real distro's stock Nginx.
        result=subprocess.run(['bash',str(ROOT/'tests/nginx.sh')],capture_output=True,timeout=120)
        for line in result.stdout.decode().splitlines():
            print('TWM_HTTPS_FIXTURE '+line,flush=True)
        assert result.returncode==0,'private HTTPS/SNI fixture failed'
        print('TWM_HTTPS_SNI_RELOAD_OK '+subprocess.check_output(['nginx','-v'],stderr=subprocess.STDOUT,timeout=5).decode().strip(),flush=True)
        engine=setup()
        old=engine.local_receipt(allow_legacy=True)
        private=layout.backups/'baseline-isolation'; private.mkdir(0o700)
        probe=engine.isolation.prepare(private/'root',layout.binary)
        # Inspect the real effective leaf contract for the same trusted path
        # and single property the production isolated service receives.
        inspect_io="from pathlib import Path; p=Path('/proc/self/cgroup').read_text().strip()[4:]; print((Path('/sys/fs/cgroup')/p/'io.max').read_text(),end='')"
        effective=s.update_run(['systemd-run','--quiet','--wait','--pipe','--collect',
            '--property=IOWriteBandwidthMax='+str(probe)+' 4194304',
            '/usr/bin/python3','-c',inspect_io]).decode()
        s.update_isolated_io_contract(effective)
        device=probe.stat().st_dev; filesystem=f'{os.major(device)}:{os.minor(device)}'
        assert filesystem!=effective.split()[0], 'partition/backing-device distinction was not exercised'
        print('TWM_PARTITION_IO_CONTRACT_OK filesystem='+filesystem+' effective='+effective.strip(),flush=True)
        engine.isolation.run(probe,'3.5.12')
        print('TWM_BASELINE_ISOLATION_OK official 3.5.12, private UID/CAP_NET_ADMIN/WEB/strict parser/quota/shutdown',flush=True)
        # Separate CI-only noncanonical persisted-user regression. Never seed
        # the live deployment used by the production Update/power-cut tests.
        synthetic=engine.isolation.prepare(private/'synthetic-root',ARTIFACTS/'x86_64/candidate')
        quota=synthetic/'var/lib/telemt/state/telemt.limit.json'
        uid=pwd.getpwnam('telemt').pw_uid; gid=pwd.getpwnam('telemt').pw_gid
        seed=dict(last_reset_epoch_secs=0,users={'web-user':dict(used_bytes=8192,last_reset_epoch_secs=1700000000)})
        fd=os.open(quota,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        try:
            os.fchown(fd,uid,gid); os.write(fd,json.dumps(seed).encode()); os.fsync(fd)
        finally: os.close(fd)
        s.update_fsync(quota.parent)
        engine.isolation.run(synthetic,'3.5.13',rehearsal=True)
        canonical=s.update_quota_read(quota,uid)
        assert canonical['last_reset_epoch_secs']==1700000000
        s.update_quota_preserve(seed,quota,uid)
        # The next Fresh account can reuse this UID. Its ownership scan must
        # not see files from the completed synthetic rehearsal.
        engine.discard_private(private)
        print('TWM_SYNTHETIC_QUOTA_CANONICALIZED_OK separate CI-only user state; two isolated runtime cycles',flush=True)
        sys.path.insert(0,str(ROOT/'tests'))
        import update_isolation_guest
        update_isolation_guest.run(s,engine,ROOT)
        import update_filesystem_guest
        update_filesystem_guest.run(s,engine)
        before=engine.immutable()
        journal=measured_update(engine,'legacy')
        assert engine.immutable()==before|{
            'gate':s.update_hash(layout.dropin)['sha256'],'recovery-unit':s.update_hash(layout.recovery_unit)['sha256']}
        assert len(list(layout.stash.iterdir()))==1
        assert s.UpdateTree.validate(s.update_json(s.update_read(layout.backup(journal['transaction_id'])/'stopped-data-index.json',64*s.UPDATE_CHUNK)))
        stopped=layout.trees(journal['transaction_id'])/'old/state/telemt.limit.json'
        assert s.update_quota_read(stopped,pwd.getpwnam('telemt').pw_uid)==dict(last_reset_epoch_secs=0,users={})
        print('TWM_EMPTY_QUOTA_UPDATE_OK official 3.5.12 -> 3.5.13; actual stopped empty quota; rehearsal and activation',flush=True)
        check=s.update_run(['bash','/opt/telemt-web-manager/telemt-web-manager.sh','--check'],timeout=240)
        assert b'Check result: OK' in check and b'tg://' not in check
        assert len(list(layout.stash.iterdir()))==1,'read-only compatibility scratch survived Check'
        print('TWM_REAL_OFFLINE_CHECK_OK receipted 3.5.13, no GitHub/NIC, real private parser, scratch reaped',flush=True)
        print('TWM_REAL_UPDATE_OK 3.5.12 -> 3.5.13; unchanged TOML/unit/Nginx/certificate/WEB link; verified restart; one LKG',flush=True)
        authority=arm_terminal_housekeeping(engine)
        s.update_write_json(PHASE,dict(stage='committed-boot',authority=authority))
        print('TWM_REBOOT_REQUEST committed generation',flush=True)
        s.update_run(['systemctl','reboot']); return
    phase=s.update_json(s.update_read(PHASE)); stage=phase['stage']
    old_canary=layout.data/'crash-old-state'
    if stage=='committed-boot':
        assert_terminal_housekeeping_boot('3.5.13',phase['authority'],'COMMITTED')
        print('TWM_COMMITTED_BOOT_OK new 3.5.13 authoritative, exact ExecCondition and real recovery unit',flush=True)
        # Return to the exact old retained generation in this DISPOSABLE fixture,
        # then crash a SECOND genuine production Update after candidate startup.
        engine=s.UpdateEngine(); engine.systemd.stop(candidate=True)
        journal=engine.journal.read(); trees=layout.trees(journal['transaction_id']); index=engine.snapshot_index()
        engine.rename(layout.data,trees/'previous-accepted-fixture')
        # This fixture was added after commit-time normalization. Retain its
        # bytes without keeping the old account alive outside managed DATA.
        engine.normalize(trees/'previous-accepted-fixture')
        old=journal['old']['receipt']
        engine.tree.clone(trees/'old',layout.data,index,normalized=True)
        s.update_write(old_canary,b'original DATA')
        engine.publish_binary(layout.backup(journal['transaction_id'])/'old-binary',old['binary'])
        engine.publish_receipt(old)
        journal.update(phase='ROLLBACK_COMPLETE',intent=None,restored=True,lkg=journal['transaction_id'])
        engine.journal.publish(); engine.systemd.start()
        class PowerLoss(s.UpdateSystemd):
            def stop(self,candidate=False):
                if crash.journal.value['intent']!='STOP_CANDIDATE':
                    return super().stop(candidate)
                # The first real acceptance passed. Cut power with the
                # candidate still serving, before executing the restart.
                assert crash.journal.value['phase']=='CANDIDATE_RUNNING'
                s.update_write(old_canary,b'candidate DATA')
                path=layout.data/'state/crash-candidate-only'
                fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
                try: os.write(fd,b'must disappear on full old recovery'); os.fchown(fd,crash.tree.uid,crash.tree.gid); os.fsync(fd)
                finally: os.close(fd)
                s.update_fsync(path.parent)
                s.update_write_json(PHASE,dict(stage='pending-boot',old=old))
                print('TWM_HARD_POWERLOSS_READY actual production Update: nonterminal candidate active; durable journal + sealed original FULL DATA',flush=True)
                while True: time.sleep(1)
        crash=s.UpdateEngine(systemd=PowerLoss(layout),releases=RecordedReleases())
        with s.update_exclusive_lock(layout,inherit=False): crash.update()
        raise AssertionError('power-loss fixture was not reached')
    if stage=='pending-boot':
        deadline=time.monotonic()+180
        previous=None
        while True:
            current=s.UpdateJournal(layout).read()
            status=(current['phase'],current['intent'])
            if status!=previous: print('TWM_BOOT_RECOVERY_STAGE '+repr(status),flush=True); previous=status
            assert current['phase']!='CRITICAL','real boot recovery failed closed'
            if current['phase'] in s.UPDATE_TERMINAL: break
            assert time.monotonic()<deadline; time.sleep(.2)
        completed=time.monotonic()
        started=int(s.update_run(['systemctl','show','telemt-web-manager-recovery.service',
                                  '-pExecMainStartTimestampMonotonic','--value']))/1_000_000
        assert 0<started<completed
        engine=assert_running('3.5.12')
        journal=s.UpdateJournal(layout).read(); assert journal['phase']=='ROLLBACK_COMPLETE'
        assert engine.immutable()==journal['immutable']
        assert s.UpdateReceipt.read(layout.receipt)==phase['old']
        assert s.update_read(old_canary)==b'original DATA'
        assert not (layout.data/'state/crash-candidate-only').exists()
        assert s.update_quota_read(layout.data/'state/telemt.limit.json',pwd.getpwnam('telemt').pw_uid)==dict(last_reset_epoch_secs=0,users={})
        print(f'TWM_RECOVERY_TIMING seconds recovery_start_to_rollback_complete={completed-started:.3f}',flush=True)
        print('TWM_NONTERMINAL_BOOT_OK old 3.5.12 binary + FULL DATA + receipt restored; no candidate-only file; real old health; gate opens only after supervised restore',flush=True)
        authority=arm_terminal_housekeeping(engine)
        s.update_write_json(PHASE,dict(stage='rollback-terminal-boot',authority=authority))
        print('TWM_REBOOT_REQUEST rollback terminal with pending housekeeping',flush=True)
        s.update_run(['systemctl','reboot']); return
    if stage=='rollback-terminal-boot':
        engine=assert_terminal_housekeeping_boot('3.5.12',phase['authority'],'ROLLBACK_COMPLETE')
        measured_update(engine,'retry')
        assert s.update_read(old_canary)==b'original DATA'
        fresh_baseline_acceptance()
        print('TWM_BOOT_ALL_PASS',flush=True)
        s.update_run(['systemctl','poweroff']); return
    raise ValueError('unexpected boot fixture phase')


try: main()
except BaseException:
    if layout.journal.exists():
        try:
            value=s.UpdateJournal(layout).read()
            print('TWM_FAILURE_JOURNAL '+repr((value['phase'],value['intent'],value['error'])),flush=True)
            evidence=layout.backup(value['transaction_id'])/'recovery-failure.json'
            if evidence.exists(): print('TWM_FAILURE_RECOVERY_EVIDENCE '+s.update_read(evidence,4096).decode().strip(),flush=True)
            raw=s.update_run(['systemctl','show','telemt-web-manager-recovery.service','-pActiveState','-pSubState','-pResult','-pExecMainStatus']).decode()
            print('TWM_FAILURE_RECOVERY_STATUS '+repr(raw),flush=True)
        except (ValueError,OSError): pass
    for frame in traceback.extract_tb(sys.exc_info()[2]):
        print('TWM_FAILURE_SITE '+Path(frame.filename).name+':'+str(frame.lineno)+':'+frame.name,flush=True)
    print('TWM_BOOT_FAIL '+type(sys.exc_info()[1]).__name__,flush=True)
    subprocess.run(['systemctl','poweroff'],check=False)
    raise SystemExit(1)
