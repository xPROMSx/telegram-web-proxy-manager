"""Exercise the actual Bash selections offline, before any privileged fixtures."""
from pathlib import Path
import subprocess
import unittest

import three_x_ui

ROOT = Path(__file__).resolve().parents[1]


class ShardTests(unittest.TestCase):
    def test_uninstall_coverage(self):
        # Stop before root/unshare. Never execute the fixture in Static.
        path = 'tests/uninstall.sh'
        plan, marker, _ = (ROOT/path).read_text().partition('(( EUID == 0 ))')
        self.assertTrue(marker)

        def cases(*args):
            script = plan + '\nprintf "%s\\n" "${scenarios[@]}"'
            return subprocess.check_output(['bash', '-c', script, path, *args], cwd=ROOT, text=True).splitlines()

        all_cases = cases()
        self.assertEqual(len(all_cases), 58)
        self.assertEqual(len(set(all_cases)), 58)
        self.assertEqual(cases('--includes'), all_cases)
        independent = {s for s in all_cases if s.endswith(('-direct', '-standalone'))
                       or s == 'preserve-legacy-http-includes'}
        self.assertEqual(len(independent), 18)
        combined = []
        for profile in ([], ['--includes']):
            first, second = (cases('--part', number, *profile) for number in ('1', '2'))
            self.assertEqual((len(first), len(second)), (21, 28))
            self.assertFalse(any(s.endswith('-generation') for s in first))
            self.assertEqual(len(set(first + second)), len(first + second))
            combined.extend(first + second)
        self.assertCountEqual(combined, all_cases + [s for s in all_cases if s not in independent])

    def test_uninstall_parts_select_their_own_fixture(self):
        path = 'tests/uninstall.sh'
        plan = (ROOT/path).read_text().split('(( EUID == 0 ))')[0]
        script = plan + r'''
sandbox=generated
python3() { [[ $2 == "$sandbox/includes" && $6 == includes ]]; }
select_fixture "$@"
printf '%s' "$TWM_TEST_NGINX_FIXTURE"
'''
        for part in ('1', '2'):
            for args, fixture in (([], 'tests/fixtures/nginx-3x-ui'), (['--includes'], 'generated/includes')):
                command = ['bash', '-c', script, path, '--part', part, *args]
                self.assertEqual(subprocess.check_output(command, cwd=ROOT, text=True), fixture)

    def test_nginx_coverage(self):
        # Record calls instead of downloading profiles or starting Nginx.
        script = r'''
exec 3>&1
python3() { [[ $6 == "${2##*/}" ]]; printf 'render %s\n' "$6" >&3; }
bash() { printf '%s %s\n' "$1" "${2##*/}" >&3; }
source "$0" "$@" >/dev/null
'''

        def calls(*args):
            return subprocess.check_output(['bash', '-c', script, 'tests/three-x-ui.sh', *args],
                                           cwd=ROOT, text=True).splitlines()

        full = calls()
        first, second = calls('--part', '1'), calls('--part', '2')
        self.assertEqual(first + second, full)
        self.assertEqual(len(first), 4 * 5)
        self.assertEqual(len(second), 4 * 5 + 2)
        expected = []
        for name in three_x_ui.PROFILES:
            expected.append(f'render {name}')
            if name != 'v1.6.2':
                expected.extend(f'tests/{test}.sh {name}' for test in ('fresh', 'nginx-rollback', 'acme'))
            expected.append(f'tests/nginx.sh {name}')
        self.assertCountEqual(full, expected)
