"""Ubuntu HTTP defaults, direct TLS and the boundary to existing SNI routers."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_safety import s


class DirectHTTPS(unittest.TestCase):
    host = 'proxy.example.com'

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.plan = self.root/'plan.json'
        self.main = self.root/'nginx.conf'
        self.main.write_text('events {} http { include conf.d/*.conf; include sites-enabled/*; }')
        for name in ('conf.d', 'sites-enabled'):
            (self.root/name).mkdir()
        self.site = self.root/'sites-enabled/default'

    def web(self, **kwargs):
        s.nginx_plan(self.root, self.host, self.plan, site_digest='a'*64,
                     manifest=self.root/'manifest.json', **kwargs)
        return json.loads(self.plan.read_text())

    def apply(self, plan):
        for edit in plan['edits']:
            path = Path(edit['path'])
            if edit['content'] is None:
                s.planned_unlink(self.plan, str(path))
            else:
                self.assertFalse(path.exists())
                path.write_text(edit['content'])

    def test_default_and_implicit_server_keep_precedence(self):
        for flag in (' default_server', ''):
            with self.subTest(flag=flag):
                original = (f'server {{ listen 80{flag}; listen [::]:80{flag}; server_name _; }}'
                            f'server {{ listen 443 ssl{flag}; server_name existing.example.com; }}')
                self.site.write_text(original)
                with patch.object(s,'nginx_server_http2',return_value=False):
                    web = self.web()
                self.assertEqual(web['mode'], 'direct')
                self.assertEqual(len(web['edits']), 1)
                source = web['edits'][0]['content']
                for literal in ('listen 443 ssl http2;', 'X-Forwarded-For $realip_remote_addr;',
                                '127.0.0.1:18080', 'access_log off;', 'error_log /dev/null crit;'):
                    self.assertIn(literal, source)
                for literal in ('proxy_protocol', '7444', '$http_x_forwarded_for'):
                    self.assertNotIn(literal, source)
                s.acme_plan(self.root, self.host, self.plan, '/var/lib/telemt-web-manager-acme')
                acme = json.loads(self.plan.read_text())
                self.apply(acme)
                self.apply(self.web())
                self.assertEqual(self.web()['edits'], [])
                http = s.exact(s.Nginx(self.root).read(self.main),'http')[0]
                self.assertEqual([n.path for n in s.exact(http.children,'server')][:2], [self.site]*2)
                self.apply(self.web(uninstall=True))
                self.assertEqual(self.site.read_text(), original)
                Path(acme['edits'][0]['path']).unlink()

    def test_installed_http2_variant_survives_upgrade(self):
        for supported in (False,True):
            with self.subTest(supported=supported):
                with patch.object(s,'nginx_server_http2',return_value=supported):
                    plan=self.web()
                self.apply(plan)
                vhost=Path(plan['vhost'])
                source=vhost.read_text()
                self.assertIn('listen 443 ssl;\n    http2 on;' if supported else 'listen 443 ssl http2;',source)
                with patch.object(s,'nginx_server_http2',side_effect=AssertionError):
                    self.assertEqual(self.web()['edits'],[])
                    vhost.write_text(source.replace('http2','http2 off'))
                    with self.assertRaises(ValueError): self.web()
                    vhost.write_text(source)
                    self.apply(self.web(uninstall=True))

    def test_absence_requires_both_paths_and_no_active_route(self):
        def absent(mode='direct'):
            plan,_=s.nginx_absence_plan(self.root,self.host,self.plan,'/var/lib/telemt-web-manager-acme',mode)
            return plan
        plan=self.web()
        self.apply(plan)
        web=Path(plan['vhost'])
        copy=self.root/'conf.d/telemt-web-manager.conf'
        copy.write_bytes(web.read_bytes())
        with self.assertRaisesRegex(ValueError,'duplicate'): self.web(uninstall=True)
        self.assertEqual(copy.read_bytes(),web.read_bytes())
        with self.assertRaises(ValueError): absent()
        web.unlink()
        with self.assertRaises(ValueError): absent()
        copy.rename(self.site)
        with self.assertRaises(ValueError): absent()
        self.site.write_text('server { listen 443 ssl; server_name proxy.example.com; }')
        with self.assertRaises(s.NginxDomainInUse): absent()
        self.site.unlink()
        late=self.root/'sites-enabled/zzz-other.conf'
        late.write_text('server { listen 443 ssl; server_name other.example.com; }')
        with self.assertRaises(ValueError): absent('stream')
        self.assertEqual(absent()['edits'],[])
        with self.assertRaisesRegex(ValueError,'default_server'): self.web()

    def test_changed_vhost_or_missing_route_is_never_adopted(self):
        web = self.web()
        self.apply(web)
        vhost = Path(web['edits'][0]['path'])
        vhost.write_text(vhost.read_text().replace('access_log off;', 'access_log on;'))
        with self.assertRaises(ValueError): self.web()
        vhost.unlink()
        (self.root/'manifest.json').write_text('{}')
        with self.assertRaises(ValueError): self.web()

    def test_conflicts_do_not_edit_foreign_sites(self):
        for directive in ('listen 443 ssl proxy_protocol;', 'listen 127.0.0.1:80;',
                          'listen 443;', 'listen 80; server_name PROXY.example.com;',
                          'listen 80; server_name *.example.com;'):
            with self.subTest(directive=directive):
                body = 'server { '+directive+' }'
                self.site.write_text(body)
                with self.assertRaises(ValueError): self.web()
                self.assertEqual(self.site.read_text(), body)

    def test_webroot_does_not_claim_an_unused_origin_candidate(self):
        self.site.write_text('server { listen 127.0.0.1:18081; server_name local; }')
        self.web(site_port=18082)
        s.acme_plan(self.root,self.host,self.plan,'/var/lib/telemt-web-manager-acme')
        self.assertEqual(len(json.loads(self.plan.read_text())['edits']),1)

    def test_foreign_default_after_include_must_survive(self):
        self.main.write_text('events {} http { include conf.d/*.conf; server { listen 80; } }')
        with self.assertRaisesRegex(ValueError,'default_server'): self.web()

    def test_default_order_is_per_port(self):
        # This file sorts after the new ACME site but before the HTTPS site.
        between=self.site.parent/'zz-telemt-web-manager-b.conf'
        between.write_text('server { listen 443 ssl; server_name www.example.org; }')
        self.assertEqual(len(self.web()['edits']),1)
        between.write_text('server { listen 80; server_name www.example.org; }')
        with self.assertRaisesRegex(ValueError,'listen 80'): self.web()

    def test_ipv6_default_order_is_independent(self):
        self.site.write_text('server { listen 80 default_server; listen 443 ssl default_server; }')
        late=self.site.parent/'zzz-other.conf'
        for address in ('[::]:80','[::]:443 ssl'):
            late.write_text(f'server {{ listen {address}; }}')
            self.web()
            with self.assertRaisesRegex(ValueError,'default_server'):
                self.web(ipv6=True)
            late.write_text(f'server {{ listen {address} default_server; }}')
            self.web(ipv6=True)
        self.assertFalse(s.nginx_http_file(self.root).exists())

    def test_dual_stack_retained_acme(self):
        root=self.root/'acme'
        (root/'.well-known/acme-challenge').mkdir(parents=True)
        marker=root/'.telemt-web-manager'
        marker.write_text(self.host+'\n')
        s.acme_plan(self.root,self.host,self.plan,root)
        self.apply(json.loads(self.plan.read_text()))
        acme=s.nginx_http_file(self.root,True)
        with self.assertRaisesRegex(ValueError,'AAAA'):
            self.web(ipv6=True,acme_root=root)
        acme.unlink()
        s.acme_plan(self.root,self.host,self.plan,root,ipv6=True)
        self.apply(json.loads(self.plan.read_text()))
        saved=acme.read_text()
        self.assertIn('listen [::]:80;',saved)
        with self.assertRaises(ValueError): s.acme_state(self.root,self.host,root)
        marker.write_text(s.acme_marker(self.host,True))
        s.acme_state(self.root,self.host,root)
        for per_server in (False,True):
            with patch.object(s,'nginx_server_http2',return_value=per_server):
                plan=self.web(ipv6=True,acme_root=root)
            self.apply(plan)
            web=Path(plan['vhost'])
            source=web.read_text()
            self.assertIn('listen [::]:443 ssl'+(';' if per_server else ' http2;'),source)
            self.assertEqual(self.web(acme_root=root)['edits'],[])
            web.write_text(source.replace('[::]:443','[::]:444'))
            with self.assertRaises(ValueError): self.web(uninstall=True,acme_root=root)
            web.write_text(source)
            self.apply(self.web(uninstall=True,acme_root=root))
            self.assertEqual(acme.read_text(),saved)
        acme.write_text(s.render_acme(self.host,root))
        with self.assertRaises(ValueError): s.acme_state(self.root,self.host,root)

    def test_reinstall_with_acme_in_earlier_include(self):
        sites=self.site.parent
        sites.rmdir()
        s.acme_plan(self.root,self.host,self.plan,'/var/lib/telemt-web-manager-acme')
        self.apply(json.loads(self.plan.read_text()))
        self.apply(self.web())
        self.apply(self.web(uninstall=True))
        acme=self.root/'conf.d/telemt-web-manager-acme.conf'
        saved=acme.read_bytes()
        sites.mkdir()
        neighbor=sites/'www.example.org.conf'
        neighbor.write_text('server { listen 443 ssl; server_name www.example.org; }')
        plan=self.web()
        web=sites/'zz-telemt-web-manager.conf'
        self.assertEqual([e['path'] for e in plan['edits']],[str(web)])
        self.apply(plan)
        http=s.exact(s.Nginx(self.root).read(self.main),'http')[0]
        self.assertEqual([n.path for n in s.exact(http.children,'server')],[acme,neighbor,web,web])
        self.apply(self.web(uninstall=True))
        late=neighbor.rename(sites/'zzz-other.conf')
        with self.assertRaisesRegex(ValueError,'listen 443'): self.web()
        self.assertFalse(web.exists())
        late.write_text('server { listen 443 ssl default_server; server_name www.example.org; }')
        self.apply(self.web())
        self.assertEqual(acme.read_bytes(),saved)

    def test_local_names_and_wildcard_sockets(self):
        local = 'server { listen 127.0.0.1:8080; server_name *.example.net; }'
        self.site.write_text(local)
        self.apply(self.web())
        self.assertEqual(self.web()['edits'], [])
        self.apply(self.web(uninstall=True))
        self.assertEqual(self.site.read_text(),local)
        for public in ('listen *:80;', 'listen *:443 ssl;', 'listen 80;', 'listen 443 ssl;'):
            for name in (self.host,'*.example.com'):
                with self.subTest(public=public,name=name):
                    local_port='listen 127.0.0.1:8080;'
                    for ports in (local_port+public, public+local_port):
                        self.site.write_text(f'server {{ {ports} server_name {name}; }}')
                        with self.assertRaises(ValueError): self.web()
        for socket in ('', 'listen 127.0.0.1:18080;', 'listen 18081;'):
            self.site.write_text('server { '+socket+' server_name '+self.host+'; }')
            with self.assertRaises(ValueError): self.web()

    def test_wildcard_sockets_only(self):
        self.site.write_text('server { listen *:80; listen *:443 ssl; server_name other.example.com; }')
        self.assertEqual(len(self.web()['edits']),1)

    def test_uninstall_plan_errors_stop_before_confirmation(self):
        from test_ui import terminal
        code = r"""source ./telemt-web-manager.sh
STATE=$1 UNIT=$1/unit FAULT=$2
shift 2
if [[ $FAULT != absent ]]; then touch "$STATE/manifest.json"; fi
generate_unit >"$UNIT"
preflight() { :; }; take_lock() { :; }; recover_update() { :; }; need() { :; }
managed_dropins() { :; }; nginx_test() { :; }; nginx_runtime_identity() { :; }
validate_certificate() { :; }; certificate_renewal_contract() { :; }; renewal_deploy_hook_contract() { :; }
systemctl() {
    case $* in
        *FragmentPath*) echo "$UNIT";;
        *ActiveState*) echo active;;
        is-enabled*) echo enabled;;
        is-active*) :;;
        *) echo MUTATION; exit 86;;
    esac
}
helper() {
    case $1 in
        uninstall-plan) echo '{"certificate":{"domain":"proxy.example.com"}}' >"$2";;
        nginx-uninstall-plan)
            echo planner-called >&2
            case $FAULT in
                refused) return 17;;
                missing) return 0;;
                invalid) echo '{"mode":"other"}' >"$4";;
            esac;;
        *) exit 87;;
    esac
}
backup_begin() { echo MUTATION; exit 86; }
main "$@"
"""
        for fault in ('absent','refused','missing','invalid'):
            for args,answer in (((),b'2\n6\nn\n'),((),b'1\n6\nn\n'),
                                (('--uninstall','--confirm-uninstall'),b'')):
                with self.subTest(fault=fault,args=args,answer=answer):
                    status,output,_=terminal(code,answer,args=(self.root,fault,*args))
                    self.assertNotEqual(status,0)
                    self.assertNotIn(b'MUTATION',output)
                    self.assertNotIn(b'UNINSTALL',output)
                    self.assertEqual(b'planner-called' in output, fault!='absent')
                    if fault=='refused': self.assertEqual(status,17)
                    if fault in ('missing','invalid'): self.assertIn(b'nginx-plan.json',output)

    def test_available_include_directory(self):
        self.site.parent.rmdir()
        neighbor=self.root/'conf.d/default.conf'
        neighbor.write_text('server { listen 80; server_name _; }')
        web=self.web()
        self.assertEqual(Path(web['vhost']).parent,neighbor.parent)
        s.acme_plan(self.root,self.host,self.plan,'/var/lib/telemt-web-manager-acme')
        self.assertEqual(Path(json.loads(self.plan.read_text())['acme']).parent,neighbor.parent)
        neighbor.unlink()
        neighbor.parent.rmdir()
        with self.assertRaisesRegex(ValueError,'include'): self.web()
        self.assertFalse(neighbor.parent.exists() or self.site.parent.exists())

    def test_stopped_nginx_and_foreign_ports(self):
        from test_ui import terminal
        code = '''source ./telemt-web-manager.sh
TMP=$1 NGINX_ROOT=$1 STATE=$1/state MENU_ACTION=1 UI_INTERACTIVE=1 UI_LANG=$2 BUSY=$3
DOMAIN=proxy.example.com SITE_DIGEST=$(printf 'a%.0s' {1..64})
nginx_test() { echo validated; }
nginx_runtime_identity() { echo verified; }
nginx_port_owned() { return 1; }
systemctl() { [[ $1 == start ]] || return 1; echo started; }
ss() { if [[ $* == *":$BUSY" ]]; then echo busy; fi; }
select_site_port || { echo exhausted; exit 1; }
echo "chosen=$SITE_PORT"
nginx_plan
prepare_nginx'''
        def occupied(ports):
            self.site.write_text('server { '+''.join(f'listen 127.0.0.1:{p};' for p in ports)+' }')
        occupied(range(18081,18091))
        result,output,_=terminal(code,b'y\n',args=(self.root,'en','none'))
        self.assertNotEqual(result,0)
        self.assertIn(b'exhausted',output)
        self.assertNotIn(b'started',output)
        occupied([18081])
        for lang in ('ru','en'):
            for busy,answer,success in (('7444',b'y\n',True),('none',b'n\n',False),('18082',b'y\n',True),
                                        ('443',b'y\n',False),('80',b'y\n',False)):
                with self.subTest(busy=busy,lang=lang,answer=answer):
                    result,output,_=terminal(code,answer,args=(self.root,lang,busy))
                    self.assertEqual(result==0,success)
                    self.assertIn(b'chosen=18083' if busy=='18082' else b'chosen=18082',output)
                    self.assertIn(b'validated',output)
                    self.assertEqual(b'started' in output,success)
                    if not success:
                        self.assertIn(('Порт TCP' if lang=='ru' else 'TCP port').encode()
                                      if busy!='none' else b'nginx.service',output)

    def test_stream_remnants_do_not_select_direct(self):
        (self.root/'stream-sni.d').mkdir()
        with self.assertRaises(ValueError): self.web()

    def test_simple_site_without_listen_uses_port_80(self):
        from contextlib import redirect_stdout
        import io
        self.site.write_text('server { server_name other.example.com; }')
        output=io.StringIO()
        with redirect_stdout(output):
            s.port80_config(self.root)
        self.assertEqual(output.getvalue(),'1\n')
        self.assertEqual(self.web()['mode'],'direct')

    def test_lite_with_only_the_http_include_is_not_a_new_direct_install(self):
        (self.root/'xray-auto-lite-http.inc').write_text('server { listen 80; }')
        self.main.write_text('events {} http { include xray-auto-lite-http.inc; include conf.d/*.conf; }')
        with self.assertRaisesRegex(ValueError,'SNI'): self.web()

    def test_lost_sni_map_explains_how_to_restore_the_router(self):
        self.main.write_text(self.main.read_text()+'stream { include stream-enabled/*.conf; }')
        with self.assertRaisesRegex(ValueError,'SNI.*Восстановите'): self.web()

    def test_fresh_inline_would_replace_foreign_file(self):
        self.main.write_text(self.main.read_text()+'''
stream { map $ssl_preread_server_name $route { default neighbor; }
upstream neighbor { server 127.0.0.1:8443; }
server { listen 443; proxy_protocol on; ssl_preread on; proxy_pass $route; } }''')
        with self.assertRaises(ValueError): self.web()


def ubuntu_nginx():
    """Only called inside the disposable, offline boot image before guest prep."""
    import http.server
    import os
    import socket
    import ssl
    import subprocess
    import threading
    import time

    assert Path('/.dockerenv').exists() and os.geteuid() == 0
    root = Path('/etc/nginx')
    host = DirectHTTPS.host
    cert = Path('/etc/letsencrypt/live')/host
    cert.mkdir(parents=True)
    chain, key = cert/'fullchain.pem',cert/'privkey.pem'
    def run(*args):
        return subprocess.run(args, capture_output=True, check=True,timeout=15).stdout
    run('openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','2','-subj','/CN='+host,
        '-addext', 'subjectAltName=DNS:*.example.com,DNS:www.example.org','-keyout',key,'-out',chain)
    class Origin(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(self.headers['X-Forwarded-For'].encode())
        def log_message(self,*args): pass
    def get(name, port, path='/', address='127.0.0.1'):
        scheme = 'https' if port == 443 else 'http'
        return run('curl','--noproxy','*','-fsS','--max-time','2','--cacert',chain,
                   '--resolve',f'{name}:{port}:{address}','-H','X-Forwarded-For: 192.0.2.2',
                   f'{scheme}://{name}{path}')
    tls=ssl.create_default_context(cafile=str(chain))
    tls.set_alpn_protocols(['h2','http/1.1'])
    def alpn(name,address='127.0.0.1'):
        with socket.create_connection((address,443),timeout=3) as sock:
            with tls.wrap_socket(sock,server_hostname=name) as client:
                return client.selected_alpn_protocol()
    def neighbor_alpn():
        return tuple(alpn(name) for name in ('other.example.com','unknown.example.com'))
    def routed():
        code = '''source /src/telemt-web-manager.sh
NGINX_MODE=direct TMP=/tmp SITE_ROOT=/tmp
http_ok --cacert "$1" --resolve "$2:443:127.0.0.1" "https://$2/"'''
        return subprocess.run(['bash','-c',code,'probe',chain,host],capture_output=True,timeout=10).returncode == 0
    Path('/tmp/index.html').write_bytes(b'127.0.0.1')
    def neighbors(ports):
        return [get(name,port,address=address) for address in addresses for port in ports for name in ('other.example.com','unknown.example.com')]
    def wait(predicate):
        for _ in range(80):
            try:
                if predicate(): return
            except subprocess.CalledProcessError: pass
            time.sleep(.05)
        raise AssertionError('Nginx route did not converge')
    def apply():
        for edit in json.loads(plan.read_text())['edits']:
            if edit['content'] is None: s.planned_unlink(plan,edit['path'])
            else:
                with open(edit['path'],'x') as output: output.write(edit['content'])
        reload_nginx()
    def reload_nginx():
        run('nginx','-t')
        # A response from a new worker does not mean all the old workers
        # stopped accepting TLS connections. Sample ALPN after the handover.
        master=Path('/run/nginx.pid').read_text().strip()
        children=Path(f'/proc/{master}/task/{master}/children')
        previous=set(children.read_text().split())
        assert previous
        run('nginx','-s','reload')
        wait(lambda: bool(current:=set(children.read_text().split())) and previous.isdisjoint(current))
    plan = Path('/tmp/twpm-plan.json')
    webroot = Path('/var/lib/telemt-web-manager-acme')
    token = webroot/'.well-known/acme-challenge/twpm'
    token.parent.mkdir(parents=True)
    token.write_text('token')
    for module in (root/'modules-enabled').glob('*stream*'): module.unlink()
    with socket.socket() as busy, http.server.HTTPServer(('127.0.0.1',18080),Origin) as origin:
        busy.bind(('127.0.0.1',7444))
        busy.listen()
        threading.Thread(target=origin.serve_forever,daemon=True).start()
        protocols=[]
        for default in ('stock','implicit','explicit','implicit80','http2','dual','conf-only','split'):
            dual = default == 'dual'
            addresses = ('127.0.0.1','[::1]') if dual else ('127.0.0.1',)
            (webroot/'.telemt-web-manager').write_text(s.acme_marker(host,dual))
            if default=='split':
                (root/'conf.d/default.conf').write_text('server { listen 80; return 200 "original"; }')
            elif default != 'stock':
                (root/'sites-enabled/default').unlink()
                flag = ' default_server' if default == 'explicit' else ''
                listen = '' if default=='implicit80' else f'listen 80{flag}; listen 443 ssl{flag}; '
                if dual: listen += 'listen [::]:80; listen [::]:443 ssl; '
                if default=='http2': listen='listen 80; listen 443 ssl http2; '
                site=root/'sites-enabled/default'
                if default=='conf-only':
                    site.parent.rmdir()
                    site=root/'conf.d/default.conf'
                site.write_text(
                    f'server {{ {listen}server_name other.example.com; '
                    f'ssl_certificate {chain}; ssl_certificate_key {key}; return 200 "neighbor"; }}')
            ports = (80,) if default in ('stock','implicit80','split') else (80,443)
            # Even with inherited RealIP trust, the proxy must use the TCP peer.
            (root/'conf.d/real-ip.conf').write_text('set_real_ip_from 127.0.0.1; real_ip_header X-Forwarded-For;')
            before = {p:p.read_bytes() for p in root.rglob('*') if p.is_file()}
            run('nginx','-t')
            run('nginx')
            try:
                replies = neighbors(ports)
                if 443 in ports: original = neighbor_alpn()
                s.acme_plan(root,host,plan,webroot,ipv6=dual)
                apply()
                wait(lambda:get(host,80,'/.well-known/acme-challenge/twpm') == b'token')
                s.acme_state(root,host,webroot)
                assert not routed(), 'a neighbor with a trusted wildcard cert must not pass HTTPS readiness'
                s.nginx_plan(root,host,plan,webroot,site_digest='a'*64,ipv6=dual)
                apply()
                wait(routed)
                assert alpn(host)=='h2'
                if dual:
                    assert alpn(host,'::1')=='h2'
                    assert get(host,443,address='[::1]')==b'::1'
                    assert get(host,80,'/.well-known/acme-challenge/twpm','[::1]')==b'token'
                if 443 in ports: shared = neighbor_alpn()
                assert get(host,443,'/inert-log-marker') == b'127.0.0.1'
                assert neighbors(ports) == replies
                assert all(p.read_bytes()==raw for p,raw in before.items())
                s.nginx_plan(root,host,plan,webroot)
                assert not json.loads(plan.read_text())['edits']
                s.nginx_plan(root,host,plan,webroot,uninstall=True)
                apply()
                wait(lambda:not routed())
                s.nginx_absence_plan(root,host,plan,webroot,'direct')
                if 443 in ports:
                    protocols.append((default,original,shared,neighbor_alpn()))
                assert neighbors(ports) == replies
                assert all(p.read_bytes()==raw for p,raw in before.items())
                assert get(host,80,'/.well-known/acme-challenge/twpm') == b'token'
                assert all(b'inert-log-marker' not in log.read_bytes() for log in Path('/var/log/nginx').glob('*.log'))
                if dual:
                    assert get(host,80,'/.well-known/acme-challenge/twpm','[::1]')==b'token'
                    print('ok - IPv4 and IPv6 TLS, HTTP/2, HTTP-01, defaults and peer address',flush=True)
                if default=='split':
                    sites=root/'sites-enabled'
                    sites.mkdir()
                    acme=root/'conf.d/telemt-web-manager-acme.conf'
                    saved=acme.read_bytes()
                    for filename,flag in (('www.example.org.conf',''),('zzz-other.conf',''),
                                          ('zzz-other.conf',' default_server')):
                        neighbor=sites/filename
                        body=(f'server {{ listen 443 ssl{flag}; server_name www.example.org; '
                              f'ssl_certificate {chain}; ssl_certificate_key {key}; return 200 "neighbor"; }}')
                        neighbor.write_text(body)
                        reload_nginx()
                        def check_neighbor():
                            assert neighbor.read_text()==body and acme.read_bytes()==saved
                            assert get('www.example.org',443)==get('unknown.example.com',443)==b'neighbor'
                            assert get(host,80,'/.well-known/acme-challenge/twpm')==b'token'
                        check_neighbor()
                        if filename=='zzz-other.conf' and not flag:
                            try:
                                s.nginx_plan(root,host,plan,webroot,site_digest='a'*64)
                            except s.SafetyRefusal as refusal:
                                assert 'default_server' in str(refusal)
                            else:
                                raise AssertionError('reinstall would replace the implicit default')
                            assert list(sites.iterdir())==[neighbor]
                        else:
                            s.nginx_plan(root,host,plan,webroot,site_digest='a'*64)
                            apply()
                            assert routed() and alpn(host)=='h2'
                            check_neighbor()
                            s.nginx_plan(root,host,plan,webroot,uninstall=True)
                            apply()
                        check_neighbor()
                        neighbor.unlink()
                    print('ok - retained ACME in conf.d, HTTPS in sites-enabled, known and unknown names',flush=True)
            finally:
                run('nginx','-s','quit')
                wait(lambda:not Path('/run/nginx.pid').exists())
            s.nginx_http_file(root,True).unlink()
        origin.shutdown()
        legacy = b'nginx/1.24.' in subprocess.check_output(['nginx','-v'],stderr=subprocess.STDOUT)
        for profile,original,shared,final in protocols:
            print('ALPN',profile,original,shared,final,flush=True)
            expected = ('h2','h2') if profile=='http2' else ('http/1.1','http/1.1')
            assert original == final == expected
            assert shared == (('h2','h2') if legacy else expected)


if __name__ == '__main__':
    ubuntu_nginx()
