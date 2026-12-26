"""Real menu/preflight/provenance; isolated tools and apt, no host package changes."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from web_link_fixture import terminal
from test_safety import ROOT

# Independent inventory of the production commands; existing platform is mocked.
TOOLS = ('curl tar openssl jq dig certbot flock ss sha256sum timeout iptables ip6tables '
         'nft conntrack getent useradd userdel groupdel awk grep sed cmp cat chmod chown cp cut '
         'date dirname id install mkdir mktemp mv readlink rm rmdir sleep stat tr uname wc '
         'unshare setpriv chroot ip mount ldd groupadd find iptables-save ip6tables-save '
         'nginx systemctl systemd-path journalctl systemd-run').split()
MANUAL = 'apt-get update && apt-get install -y --no-install-recommends'


class DependencyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.tools = self.root/'tools'; self.tools.mkdir()
        self.managed = self.root/'managed'; self.managed.mkdir()
        for name in ('binary','toml','manifest','web-link','certificate','nginx'):
            (self.managed/name).write_text('private fixture unchanged '+name)
        self.original = self.hashes()
        self.trace = self.root/'trace'
        for tool in TOOLS:
            real = shutil.which(tool)
            if real and tool in ('dirname','mktemp','rm','stat'):
                (self.tools/tool).symlink_to(real)
            else:
                (self.tools/tool).write_text('#!/bin/bash\nexit 0\n')
                (self.tools/tool).chmod(0o755)
        (self.tools/'python3').symlink_to(sys.executable)
        (self.tools/'systemd-path').write_text('#!/bin/bash\nprintf "%s\\n" "$FIXTURE_RUNTIME_PATH"\n')
        (self.tools/'apt-get').write_text('''#!/bin/bash
set -eu
printf 'apt %s frontend=%s\\n' "$*" "${DEBIAN_FRONTEND:-}" >>"$FIXTURE_TRACE"
if [[ $1 == update ]]; then [[ $FIXTURE_APT != update-fail ]]; exit; fi
[[ $FIXTURE_APT != install-fail ]] || exit 41
[[ $FIXTURE_APT != unresolved ]] || exit 0
for tool in $FIXTURE_MISSING; do
    printf '#!/bin/bash\\nexit 0\\n' >"$FIXTURE_TOOLS/$tool"
    /bin/chmod 0755 "$FIXTURE_TOOLS/$tool"
done
''')
        for tool in ('systemd-path','apt-get'): (self.tools/tool).chmod(0o755)
        self.code = '''source "$1"
NGINX_ROOT="$FIXTURE_MANAGED/etc/nginx" STATE="$FIXTURE_MANAGED/state"
platform_preflight() {
    printf 'platform %s\\n' "$BASHPID" >>"$FIXTURE_TRACE"
    [[ $FIXTURE_PLATFORM == supported ]] || die 'Unsupported fixture platform'
}
take_lock() { printf 'lock\\n' >>"$FIXTURE_TRACE"; }
recover_update() { :; }  # Lifecycle is mocked; recovery has separate crash/boot tests.
pending_update() { :; }
fixture_action() {
    printf 'action %s %s\\n' "$1" "$BASHPID" >>"$FIXTURE_TRACE"
    printf reached >"$FIXTURE_MANAGED/action"
}
install_manager() { fixture_action install; }
update_manager() { fixture_action update; }
check_manager() { fixture_action check; }
repair_manager() { fixture_action repair; }
uninstall_manager() { fixture_action uninstall; }
if [[ ${FIXTURE_READ_ERROR:-0} == 1 ]]; then
    read() {
        if [[ $* == *"Install missing packages now?"* || $* == *"Установить недостающие пакеты"* ]]; then printf %s "$3" >&2; printf -v answer '%s' y; return 1; fi
        builtin read "$@"
    }
fi
shift
main "$@"
'''
        self.env = dict(os.environ, PATH=str(self.tools), TERM='xterm',
                        FIXTURE_TOOLS=str(self.tools), FIXTURE_TRACE=str(self.trace),
                        FIXTURE_MANAGED=str(self.managed), FIXTURE_APT='success',
                        FIXTURE_RUNTIME_PATH=str(self.tools), FIXTURE_PLATFORM='supported',
                        FIXTURE_MISSING='conntrack')

    def hashes(self):
        return {p.name:hashlib.sha256(p.read_bytes()).digest() for p in self.managed.iterdir()
                if p.is_file() and p.name != 'action'}

    def run_action(self, missing=('conntrack',), answer=b'1\ny\n', args=(), language='en', **settings):
        for tool in missing: (self.tools/tool).unlink()
        env = dict(self.env, FIXTURE_MISSING=' '.join(missing), **settings)
        command = ['/bin/bash','-c',self.code,'fixture',str(ROOT/'telemt-web-manager.sh'),*args]
        if not args: answer=(b'2\n' if language=='ru' else b'1\n')+answer
        result, output = terminal(command, answer, env)
        # Message assertions are independent of the separately tested ANSI style.
        import re
        text = re.sub(r'\x1b\[[0-9;]*m','',output.decode())
        trace = self.trace.read_text() if self.trace.exists() else ''
        self.assertEqual(self.hashes(),self.original)
        self.assertNotIn('tg://',text)
        return result,text,trace

    def refused(self,result,trace):
        self.assertNotEqual(result,0)
        self.assertNotIn('action ',trace)
        self.assertNotIn('lock',trace)
        self.assertFalse((self.managed/'action').exists())

    def test_menu_yes_rechecks_and_continues_same_process(self):
        result,text,trace = self.run_action()
        self.assertEqual(result,0)
        self.assertIn('conntrack -> package: conntrack',text)
        self.assertEqual(text.count('Install missing packages now? [Y/n]'),1)
        self.assertLess(text.index('Packages to install:'),text.index('Install missing packages now?'))
        self.assertIn('apt update frontend=noninteractive',trace)
        self.assertIn('apt install -y --no-install-recommends conntrack frontend=noninteractive',trace)
        self.assertIn('Dependencies installed successfully. Continuing...',text)
        self.assertTrue((self.tools/'conntrack').exists())
        self.assertIn('action install ',trace)
        lines=trace.splitlines()
        self.assertEqual(lines[0].split()[-1],lines[-1].split()[-1])

    def test_menu_uppercase_yes(self):
        result,_,trace=self.run_action(answer=b'1\nY\n')
        self.assertEqual(result,0); self.assertIn('action install ',trace)

    def test_operation_specific_dependencies(self):
        for action in ('--install','--update','--check','--repair','--uninstall'):
            with self.subTest(action=action):
                result=subprocess.run(['/bin/bash','-c','source "$1"; dependency_commands "$2"',
                                       'fixture',str(ROOT/'telemt-web-manager.sh'),action],
                                      capture_output=True,timeout=5)
                self.assertEqual(result.returncode,0)
                commands=set(result.stdout.decode().splitlines())
                for tool in ('unshare','setpriv','chroot','ldd'):
                    self.assertEqual(tool in commands,action in ('--install','--update'))
                self.assertEqual('mkdir' in commands, action == '--install')
                self.assertTrue({'iptables','ip6tables','nft','conntrack'} <= commands)

    def test_wc_inventory_covers_normal_actions_only(self):
        code='''source "$1"
printf '%s\\n' "${TOOL_PACKAGES[wc]}"
for action in --install --update --check --repair --uninstall; do
    commands=$(dependency_commands "$action")
    [[ $'\\n'"$commands"$'\\n' == *$'\\nwc\\n'* ]] || exit 1
done
dependency_commands show-web-link
'''
        result=subprocess.run(['/bin/bash','-c',code,'fixture',str(ROOT/'telemt-web-manager.sh')],
                              env=self.env,capture_output=True,timeout=5)
        self.assertEqual(result.returncode,0,result.stderr.decode())
        self.assertEqual(result.stdout,b'coreutils\npython3\nflock\nstat\n')

    def test_menu_missing_wc_offers_coreutils_and_continues(self):
        result,text,trace=self.run_action(missing=('wc',))
        self.assertEqual(result,0)
        self.assertIn('wc -> package: coreutils',text)
        self.assertEqual(text.count('Install missing packages now? [Y/n]'),1)
        self.assertIn('apt install -y --no-install-recommends coreutils frontend=noninteractive',trace)
        self.assertTrue((self.tools/'wc').exists())
        self.assertIn('action install ',trace)

    def test_missing_wc_and_sleep_deduplicate_coreutils(self):
        result,text,trace=self.run_action(missing=('wc','sleep'))
        self.assertEqual(result,0)
        for tool in ('wc','sleep'):
            self.assertIn(tool+' -> package: coreutils',text)
        self.assertIn('Packages to install: coreutils\n',text)
        installs=[line for line in trace.splitlines() if line.startswith('apt install ')]
        self.assertEqual(installs,['apt install -y --no-install-recommends coreutils frontend=noninteractive'])
        self.assertIn('action install ',trace)

    def test_cli_missing_wc_never_prompt_or_install(self):
        result,text,trace=self.run_action(missing=('wc',),answer=b'',args=('--install',))
        self.refused(result,trace)
        self.assertIn('wc -> package: coreutils',text)
        self.assertIn(MANUAL+' coreutils',text)
        self.assertNotIn('Install missing packages now?',text)
        self.assertNotIn('apt ',trace)

    def test_decline_and_non_yes_never_install(self):
        for answer in (b'n',b'N',b'yes'):
            with self.subTest(answer=answer):
                # Each case requires a fresh private tool inventory.
                if not (self.tools/'conntrack').exists():
                    (self.tools/'conntrack').write_text('unused'); (self.tools/'conntrack').chmod(0o755)
                result,text,trace=self.run_action(answer=b'1\n'+answer+b'\n')
                self.refused(result,trace)
                self.assertNotIn('apt ',trace)
                self.assertIn('Dependency installation declined.',text)
                self.assertIn(MANUAL+' conntrack',text)
                self.trace.unlink()

    def test_consent_answers_and_read_failures(self):
        for language in ('en', 'ru'):
            for answer, accepted, settings in ((b'\n', True, {}), (b'y\n', True, {}),
                    (b'Y\n', True, {}), (b'n\n', False, {}), (b'N\n', False, {}),
                    (b'other\n', False, {}), (b' \n', False, {}),
                    (b'\t\n', False, {}), (b' y \n', False, {}), (b'\x04', False, {}),
                    (b'y\x04\x04', False, {}), (b'', False, {'FIXTURE_READ_ERROR':'1'})):
                with self.subTest(language=language, answer=answer, settings=settings):
                    (self.tools/'conntrack').write_text('unused')
                    (self.tools/'conntrack').chmod(0o755)
                    if self.trace.exists(): self.trace.unlink()
                    (self.managed/'action').unlink(missing_ok=True)
                    result, text, trace = self.run_action(answer=b'1\n'+answer, language=language, **settings)
                    prompt = ('Install missing packages now? [Y/n]' if language == 'en' else
                              'Установить недостающие пакеты сейчас? [Y/n]')
                    self.assertIn(prompt, text)
                    if accepted:
                        self.assertEqual(result, 0)
                        self.assertIn('apt install ', trace)
                        self.assertIn('action install ', trace)
                    else:
                        self.refused(result, trace)
                        self.assertNotIn('apt ', trace)

    def test_cli_install_check_update_never_prompt_even_on_tty(self):
        for action in ('--install','--check','--update'):
            with self.subTest(action=action):
                if not (self.tools/'conntrack').exists():
                    (self.tools/'conntrack').write_text('unused'); (self.tools/'conntrack').chmod(0o755)
                result,text,trace=self.run_action(answer=b'',args=(action,))
                self.refused(result,trace)
                self.assertNotIn('apt ',trace)
                self.assertNotIn('Install missing packages now?',text)
                self.assertIn(MANUAL+' conntrack',text)
                self.trace.unlink()

    def test_cli_redirected_never_prompt_or_install(self):
        (self.tools/'conntrack').unlink()
        result=subprocess.run(['/bin/bash','-c',self.code,'fixture',str(ROOT/'telemt-web-manager.sh'),'--install'],
                              env=self.env,capture_output=True,timeout=5)
        text=(result.stdout+result.stderr).decode(); trace=self.trace.read_text()
        self.refused(result.returncode,trace)
        self.assertNotIn('apt ',trace); self.assertNotIn('Install missing packages now?',text)
        self.assertIn(MANUAL+' conntrack',text)

    def test_update_failure_does_not_install_or_continue(self):
        result,text,trace=self.run_action(FIXTURE_APT='update-fail')
        self.refused(result,trace)
        self.assertIn('apt update ',trace); self.assertNotIn('apt install',trace)
        self.assertIn('apt-get update failed',text)

    def test_install_failure_does_not_continue(self):
        result,text,trace=self.run_action(FIXTURE_APT='install-fail')
        self.refused(result,trace)
        self.assertIn('apt install',trace); self.assertIn('apt-get install failed',text)

    def test_successful_apt_without_command_fails_mandatory_recheck(self):
        result,text,trace=self.run_action(FIXTURE_APT='unresolved')
        self.refused(result,trace)
        self.assertIn('Required command still missing after package installation: conntrack',text)
        self.assertNotIn('Dependencies installed successfully',text)

    def test_deduplicate_and_collect_all_fixed_packages(self):
        result,text,trace=self.run_action(missing=('dig','iptables','ip6tables','conntrack'))
        self.assertEqual(result,0)
        for tool,package in [('dig','dnsutils'),('iptables','iptables'),('ip6tables','iptables'),('conntrack','conntrack')]:
            self.assertIn(tool+' -> package: '+package,text)
        self.assertIn('apt install -y --no-install-recommends dnsutils iptables conntrack frontend=noninteractive',trace)
        self.assertEqual(text.count('Install missing packages now? [Y/n]'),1)
        self.assertLess(text.index('Packages to install:'),text.index('Install missing packages now?'))

    def test_platform_refuses_before_apt_and_action(self):
        result,text,trace=self.run_action(FIXTURE_PLATFORM='unsupported')
        self.refused(result,trace)
        self.assertNotIn('apt ',trace); self.assertNotIn('Install missing packages now?',text)
        self.assertNotIn('Missing required dependencies:',text)
        self.assertIn('Unsupported fixture platform',text)

    def test_nginx_offer_and_retry(self):
        for mode, answer, args in (('success',b'1\nn\n',()), ('success',b'',('--install',)),
                                   ('update-fail',b'1\ny\n',()), ('install-fail',b'1\ny\n',()),
                                   ('success',b'1\ny\n',())):
            with self.subTest(mode=mode, answer=answer):
                self.trace.unlink(missing_ok=True)
                result,text,trace=self.run_action(missing=('nginx','conntrack'),
                    answer=answer, args=args, FIXTURE_APT=mode)
                self.assertIn('nginx -> package: nginx',text)
                if mode == 'success' and answer.endswith(b'y\n'):
                    self.assertEqual(result,0)
                    self.assertIn('action install',trace)
                    self.assertIn('--no-remove',trace)
                else:
                    self.refused(result,trace)
                    if mode == 'success': self.assertNotIn('apt ',trace)
                for name in ('nginx','conntrack'):
                    (self.tools/name).write_text('#!/bin/bash\nexit 0\n')
                    (self.tools/name).chmod(0o755)

    def test_nginx_package_cannot_remove_or_overwrite_existing_files(self):
        root=self.managed/'etc/nginx'
        root.mkdir(parents=True)
        (root/'nginx.conf').write_text('neighbor')
        result,text,trace=self.run_action(missing=('nginx',))
        self.refused(result,trace)
        self.assertNotIn('apt ',trace)
        self.assertIn('Files preserved',text)
        self.assertEqual((root/'nginx.conf').read_text(),'neighbor')

    def test_nginx_package_paths_outside_etc_nginx(self):
        # nginx-common.postinst chmod/chowns its log path and copies the default
        # index through /var/www/html. Test an unrelated target on both releases.
        marker=self.root/'untouched'
        marker.mkdir()
        for name in ('var/log/nginx','var/www/html','var/www','var/lib/nginx',
                     'etc/systemd/system/nginx.service','usr/lib/systemd/system/nginx.service',
                     'etc/default/nginx','etc/init.d/nginx','etc/logrotate.d/nginx',
                     'etc/ufw/applications.d/nginx','usr/share/nginx/html/index.html'):
            with self.subTest(name=name):
                link=self.managed/name
                link.parent.mkdir(parents=True,exist_ok=True)
                if link.is_dir(): link.rmdir()
                link.symlink_to(marker)
                self.trace.unlink(missing_ok=True)
                try:
                    result,text,trace=self.run_action(missing=('nginx',))
                    self.refused(result,trace)
                    self.assertNotIn('apt ',trace)
                    self.assertIn(name,text)
                finally:
                    link.unlink()
                    if not (self.tools/'nginx').exists(): (self.tools/'nginx').touch(mode=0o755)

    def test_nginx_package_never_exposes_existing_html(self):
        html=self.managed/'var/www/html'
        html.mkdir(parents=True)
        for name in ('index.html','.private','link'):
            with self.subTest(name=name):
                entry=html/name
                if name=='link': entry.symlink_to(self.root/'missing')
                else: entry.write_text('private sentinel')
                self.trace.unlink(missing_ok=True)
                result,text,trace=self.run_action(missing=('nginx',))
                self.assertNotIn('apt ',trace)
                self.refused(result,trace)
                self.assertIn('/var/www/html',text)
                self.assertNotIn('private sentinel',text)
                if name=='link': self.assertTrue(entry.is_symlink())
                else: self.assertEqual(entry.read_text(),'private sentinel')
                entry.unlink()
                (self.tools/'nginx').touch(mode=0o755)
        self.trace.unlink(missing_ok=True)
        result,_,trace=self.run_action(missing=('nginx',))
        self.assertEqual(result,0)
        self.assertIn('apt install ',trace)
        self.trace.unlink()
        (html/'index.html').write_text('existing nginx site')
        result,_,trace=self.run_action(missing=())
        self.assertEqual(result,0)
        self.assertNotIn('apt ',trace)

    def test_nginx_port_conflict_before_apt(self):
        (self.tools/'ss').write_text('#!/bin/bash\necho busy\n')
        result,text,trace=self.run_action(missing=('nginx',))
        self.refused(result,trace)
        self.assertNotIn('apt ',trace)
        self.assertIn('80',text)

    def test_systemd_path_still_required_after_install(self):
        result,text,trace=self.run_action(FIXTURE_RUNTIME_PATH='/missing-fixture-runtime-path')
        self.refused(result,trace)
        self.assertEqual(trace.count('apt update '),1)
        self.assertEqual(trace.count('apt install '),1)
        self.assertIn("conntrack is installed but is not available on systemd's default executable PATH; check: systemd-path search-binaries-default",text)
        self.assertNotIn('Dependencies installed successfully',text)

    def test_uninstall_extra_tools_are_collected_before_mutation(self):
        result,text,trace=self.run_action(missing=('groupadd','find','iptables-save','ip6tables-save'),answer=b'6\ny\n')
        self.assertEqual(result,0)
        self.assertIn('apt install -y --no-install-recommends passwd findutils iptables frontend=noninteractive',trace)
        self.assertIn('action uninstall ',trace)
        self.assertEqual(text.count('Install missing packages now? [Y/n]'),1)
        self.assertLess(text.index('Packages to install:'),text.index('Install missing packages now?'))

    def test_no_missing_tools_never_apt_or_prompt(self):
        result,text,trace=self.run_action(missing=(),answer=b'1\n')
        self.assertEqual(result,0); self.assertIn('action install ',trace)
        self.assertNotIn('apt ',trace); self.assertNotIn('Install missing packages now?',text)

    def test_show_link_dependency_group_requires_no_conntrack_or_nginx(self):
        for tool in ('conntrack','certbot','nginx','ss','nft','wc'): (self.tools/tool).unlink()
        code='source "$1"; check_dependencies show-web-link'
        result=subprocess.run(['/bin/bash','-c',code,'fixture',str(ROOT/'telemt-web-manager.sh')],
                              env=self.env,capture_output=True,timeout=5)
        self.assertEqual(result.returncode,0)
        self.assertEqual(result.stdout,b''); self.assertEqual(result.stderr,b'')

    def test_missing_apt_get_refuses_without_action(self):
        (self.tools/'apt-get').unlink()
        result,text,trace=self.run_action()
        self.refused(result,trace)
        self.assertNotIn('apt ',trace)
        self.assertIn('apt-get unavailable',text)

    def test_menu_with_redirected_stdout_cannot_install(self):
        (self.tools/'conntrack').unlink()
        result,text=terminal(['/bin/bash','-c',self.code,'fixture',str(ROOT/'telemt-web-manager.sh')],
                             b'1\ny\n',self.env,output_tty=False)
        trace=self.trace.read_text() if self.trace.exists() else ''; self.refused(result,trace)
        self.assertNotIn('apt ',trace)
        self.assertNotIn(b'Install missing packages now?',text)
        self.assertIn(b'No interactive terminal; specify an action',text)
        self.assertNotIn(b'SELECT LANGUAGE',text)

    def test_russian_dependency_consent_keeps_mandatory_recheck(self):
        result,text,trace=self.run_action(language='ru')
        self.assertEqual(result,0)
        self.assertIn('Установить недостающие пакеты сейчас?',text)
        self.assertIn('Зависимости установлены',text)
        self.assertIn('apt install -y --no-install-recommends conntrack frontend=noninteractive',trace)
        self.assertIn('action install ',trace)


if __name__ == '__main__':
    unittest.main()
