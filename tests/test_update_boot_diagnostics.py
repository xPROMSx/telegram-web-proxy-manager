"""MOCK commands only: pin the observable pre-boot failure contract."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


TESTS = Path(__file__).resolve().parent
SECRET = "tg://webproxy?secret=fixture-secret-not-for-ci"


class BootDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.work = self.root / "evidence"
        scripts = self.root / "tests"
        scripts.mkdir()
        for path in [*TESTS.glob("update_boot*.sh"), TESTS / "ci_apt.sh", TESTS / "update_arm.sh"]:
            shutil.copy2(path, scripts)
        (scripts / "update_boot_host.py").write_text(
            "from pathlib import Path\nimport sys\n"
            "print('host image', sys.argv[-1])\n"
            "print('fixture host reached')\n"
            "(Path(sys.argv[2]) / 'boot-26.04' / 'disk.img').touch()\n"
        )
        self.sources = self.root / "sources"
        self.sources.mkdir()
        apt_config = self.root / "apt.conf"
        apt_config.write_text(f'Dir::Etc::sourceparts "{self.sources}/";\n'
                              f'Dir::Etc::sourcelist "{self.root / "sources.list"}";\n')
        self.mirrorlist = self.root / "runner-mirrors"
        docker = self.root / "docker"
        docker.write_text(r"""#!/usr/bin/env bash
set -Eeuo pipefail
# Model another build replacing the shared tag before any consumer runs.
for arg in "${@:2}"; do
    [[ $1 == create || $1 == run ]] || break
    case "$arg" in
        twm-boot:*|twm-arm:*) echo "$OTHER_IMAGE" >>"$TRACE" ;;
        sha256:*) echo "$arg" >>"$TRACE" ;;
    esac
done
case $1 in
    build|export)
        if [[ $1 == build ]]; then
            for arg; do
                case "$arg" in
                    id=ubuntu_mirrors,src=*) cmp -- "${arg#*,src=}" "$FIXTURE_MIRRORS"
                        printf 'mirrorlist mounted via secret\n' >"$TELEMT_UPDATE_BOOT_DIR/mirrorlist-used" ;;
                esac
            done
        fi
        if [[ $1 == "$FAIL_STAGE" ]]; then
            printf '::warning::%s No space left on device\n' "$FIXTURE_SECRET" >&2
            exit 42
        fi
        if [[ $1 == export ]]; then printf 'fixture tar'; exit 0; fi
        while (( $# )); do
            if [[ $1 == --iidfile ]]; then echo "$IMAGE" >"$2"; break; fi
            shift
        done ;;
    create) printf 'fixture-id\n' ;;
    rm) printf 'fixture-id\n' ;;
    run)
        if [[ $* == *qemu-aarch64* ]]; then exit 0; fi
        mkdir -p "$TELEMT_UPDATE_BOOT_DIR/boot-26.04"
        printf '%s\n' "$FIXTURE_SECRET" >&2
        if [[ $FAIL_STAGE == docker-prepare ]]; then
            printf 'Cannot connect to the Docker daemon: %s\n' "$FIXTURE_SECRET" >&2
            exit 125
        fi
        if [[ -n $FAIL_STAGE ]]; then
            source tests/update_boot_diagnostics.sh
            boot_logs="$TELEMT_UPDATE_BOOT_DIR/${!#}"
            exec 3>>"$boot_logs/guest-status"
            boot_stage "$FAIL_STAGE" "fixture $FAIL_STAGE" bash -c '
                printf "fixture error: Permission denied %s\n" "$FIXTURE_SECRET" >&2
                exit 43
            '
        fi ;;
    *) exit 99 ;;
esac
""")
        docker.chmod(0o700)
        self.environment = dict(os.environ, PATH=f"{self.root}:{os.environ['PATH']}",
                                TELEMT_UPDATE_BOOT_DIR=str(self.work),
                                TELEMT_UPDATE_ARTIFACTS=str(self.root / "artifacts"),
                                FIXTURE_SECRET=SECRET, APT_CONFIG=str(apt_config),
                                FIXTURE_MIRRORS=str(self.mirrorlist), TRACE=str(self.root/"trace"),
                                IMAGE="sha256:" + "a"*64, OTHER_IMAGE="sha256:" + "b"*64)

    def run_boot(self, fail="", family="26.04"):
        result = subprocess.run(
            ["bash", "tests/update_boot.sh", family], cwd=self.root,
            env=dict(self.environment, FAIL_STAGE=fail), capture_output=True, text=True,
        )
        output = result.stdout + result.stderr
        self.assertNotIn(SECRET, output)
        self.assertNotIn("::warning::", output)
        return result.returncode, output

    def test_build_identity_survives_tag_replacement_and_failed_rebuild(self):
        trace = self.root / "trace"
        for suite, count in (("boot", 2), ("arm", 1)):
            for letter, other in (("a", "b"), ("b", "a")):
                image = "sha256:" + letter*64
                self.environment.update(IMAGE=image, OTHER_IMAGE="sha256:" + other*64)
                for failure in ("", "build"):
                    with self.subTest(suite=suite, image=letter, failure=failure):
                        trace.write_text("")
                        if suite == "boot":
                            code, output = self.run_boot(failure)
                            self.assertEqual("fixture host reached" in output, not failure)
                        else:
                            code = subprocess.run(["bash", "tests/update_arm.sh"], cwd=self.root,
                                env=dict(self.environment, FAIL_STAGE=failure), capture_output=True).returncode
                        self.assertEqual(code, 42 if failure else 0)
                        self.assertEqual(trace.read_text().splitlines(), [] if failure else [image]*count)
                        if suite == "boot" and not failure:
                            self.assertIn("host image " + image, output)

    def test_success_reaches_host_and_cleans_disk_and_tar(self):
        code, output = self.run_boot()
        self.assertEqual(code, 0, output)
        self.assertIn("Boot prep start: docker-build (docker build)", output)
        self.assertIn("Boot prep start: docker-export (docker export)", output)
        self.assertIn("fixture host reached", output)
        self.assertFalse((self.work / "mirrorlist-used").exists())
        self.assertFalse((self.work / "rootfs-26.04.tar").exists())
        self.assertFalse((self.work / "boot-26.04" / "disk.img").exists())

    def test_debian_build_ignores_runner_ubuntu_mirrorlist(self):
        (self.sources / "ubuntu.sources").write_text(
            f"Types: deb\nURIs: mirror+file:{self.mirrorlist}\nSuites: noble\n")
        self.mirrorlist.write_text("https://azure.archive.ubuntu.com/ubuntu/\n")
        code, output = self.run_boot("build", "debian13")
        self.assertEqual(code, 42, output)
        self.assertFalse((self.work / "mirrorlist-used").exists())

    def test_runner_mirrorlist_is_sent_as_buildkit_secret_and_removed(self):
        for host in ("azure.archive.ubuntu.com", "us-east-2.ec2.archive.ubuntu.com"):
            with self.subTest(host=host):
                (self.sources / "ubuntu.sources").write_text(
                    f"Types: deb\nURIs: mirror+file:{self.mirrorlist}\nSuites: noble\n"
                )
                self.mirrorlist.write_text(
                    f"http://{host}/ubuntu/\tpriority:1\n"
                    "https://archive.ubuntu.com/ubuntu/\tpriority:2\n"
                )
                code, output = self.run_boot("build")
                self.assertEqual(code, 42, output)
                self.assertTrue((self.work / "mirrorlist-used").exists())
                self.assertFalse(list(self.work.glob("*/apt-mirrors.txt")))
                self.assertNotIn(host, output)

    def test_build_and_export_failures_keep_status_and_publish_only_safe_context(self):
        for command in ("build", "export"):
            with self.subTest(command=command):
                code, output = self.run_boot(command)
                self.assertEqual(code, 42, output)
                self.assertIn(f"Boot prep failed: docker-{command} (exit 42)", output)
                self.assertIn("No space left on device", output)
                self.assertNotIn("fixture host reached", output)
                logs = list(self.work.glob(f"*/docker-{command}.log"))
                self.assertTrue(logs)
                self.assertTrue(any(SECRET in log.read_text() for log in logs))
                self.assertTrue(all(log.parent.stat().st_mode & 0o077 == 0 for log in logs))

    def test_docker_run_forwards_safe_guest_status_and_keeps_exit_code(self):
        for stage in ("initramfs", "disk-create"):
            with self.subTest(stage=stage):
                code, output = self.run_boot(stage)
                self.assertEqual(code, 43, output)
                self.assertIn(f"Boot prep start: {stage} (fixture {stage})", output)
                self.assertIn(f"Boot prep failed: {stage} (exit 43)", output)
                self.assertIn("Permission denied", output)
                self.assertIn("Boot prep failed: docker-prepare (exit 43)", output)
                self.assertNotIn("fixture host reached", output)

    def test_docker_run_failure_before_guest_starts(self):
        code, output = self.run_boot("docker-prepare")
        self.assertEqual(code, 125, output)
        self.assertIn("Boot prep failed: docker-prepare (exit 125)", output)
        self.assertIn("Boot prep context: Docker daemon unavailable", output)
        self.assertNotIn("fixture host reached", output)

    def test_missing_empty_and_oversized_logs(self):
        self.work.mkdir()
        result = subprocess.run(
            ["bash", "-Eeuo", "pipefail", "-c", r"""
            source tests/update_boot_diagnostics.sh
            boot_log_context "$TELEMT_UPDATE_BOOT_DIR/missing.log"
            : >"$TELEMT_UPDATE_BOOT_DIR/empty.log"
            boot_log_context "$TELEMT_UPDATE_BOOT_DIR/empty.log"
            {
                printf '%s\n' 'No space left on device'
                printf '%20000s\n' 'padding'
                for ((line=0;line<120;line++)); do printf '%s\n' "$FIXTURE_SECRET"; done
                printf '%s\n' "Permission denied $FIXTURE_SECRET" "Permission denied $FIXTURE_SECRET"
            } >"$TELEMT_UPDATE_BOOT_DIR/large.log"
            boot_log_context "$TELEMT_UPDATE_BOOT_DIR/large.log"
            """], cwd=self.root, env=self.environment, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("log unavailable", result.stdout)
        self.assertIn("log empty", result.stdout)
        self.assertNotIn("No space left on device", result.stdout)
        self.assertNotIn(SECRET, result.stdout)
        self.assertEqual(result.stdout.count("Permission denied"), 1)
        self.assertLess(len(result.stdout), 400)

    def test_apt_build_failure_shows_phase_status_without_raw_buildkit_output(self):
        self.work.mkdir()
        result = subprocess.run(
            ["bash", "-Eeuo", "pipefail", "-c", r"""
            source tests/update_boot_diagnostics.sh
            printf '%s\n' \
                '#7 300.1 APT package download (primary): 300.000 s' \
                '#7 300.1 APT primary package download failed (exit 124)' \
                '#7 300.1 Error: Failed to fetch https://private.invalid/pkg  503 Service Unavailable' \
                '#7 300.1 APT found no mirrorlist host in the failed phase' \
                '#7 300.1 APT has no confirmed distinct reserve for /private/ubuntu.sources' \
                "ERROR: failed to solve: process $FIXTURE_SECRET did not complete successfully: exit code: 124" \
                > "$TELEMT_UPDATE_BOOT_DIR/build.log"
            boot_log_context "$TELEMT_UPDATE_BOOT_DIR/build.log"
            """], cwd=self.root, env=self.environment, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("APT primary package download failed (exit 124)", result.stdout)
        self.assertIn("APT mirror returned HTTP 503 Service Unavailable", result.stdout)
        self.assertIn("APT found no mirrorlist host", result.stdout)
        self.assertIn("APT has no confirmed distinct reserve", result.stdout)
        self.assertIn("Docker build command exit 124", result.stdout)
        self.assertNotIn(SECRET, result.stdout)
        self.assertNotIn("/private/ubuntu.sources", result.stdout)
        self.assertNotIn("private.invalid", result.stdout)

    def test_group_stops_at_first_failure_under_errexit(self):
        self.work.mkdir()
        result = subprocess.run(
            ["bash", "-Eeuo", "pipefail", "-c", r"""
            source tests/update_boot_diagnostics.sh
            boot_logs=$TELEMT_UPDATE_BOOT_DIR
            exec 3>&2
            group() {
                bash -c 'exit 47'
                touch "$boot_logs/should-not-exist"
            }
            boot_stage guest-files 'fixture commands' group
            """], cwd=self.root, env=self.environment, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 47, result.stderr)
        self.assertIn("Boot prep failed: guest-files (exit 47)", result.stderr)
        self.assertFalse((self.work / "should-not-exist").exists())
