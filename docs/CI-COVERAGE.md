# CI coverage truth table

## CI jobs and scope

`tests/ci_plan.py` classifies the exact PR head or main push, including deletions
and both sides of renames. Draft PRs follow the same rules as other PRs.

Only regular, non-executable files in the eight existing READMEs and
`docs/**` qualify as documentation. All other paths, including new files,
tests, infrastructure and policy, follow the same route.

- External PRs require FULL regardless of the branch, files or message.
- For internal PRs, Git reads the trailer block of the exact head commit.
  One `TWPM-CI: local` selects FAST or DOCS_ONLY, even on `full/`.
  One `TWPM-CI: github` selects FULL on any branch.
- Without a trailer, `full/` selects FULL. Other internal branches allow
  DOCS_ONLY and require a route for any other change.
- Main pushes ignore trailers and select DOCS_ONLY for documentation or
  FAST with Regression for everything else, including a squash or merge.
- Missing PR origin or branch, invalid revisions, unknown events, Git errors,
  empty or malformed diffs, and ambiguous or invalid internal PR trailers
  fail Scope and Required. A failed plan launches no integration or system jobs.

| GitHub jobs | DOCS_ONLY | FAST PR | FAST main | FULL |
| --- | --- | --- | --- | --- |
| Plan / Scope, CI / Commit identity, CI / Static, CI / Required | Required | Required | Required | Required |
| CI / Contracts | Skip | Required | Required | Required |
| CI / Regression | Skip | Skip | Required | Required |
| Telemt, Lifecycle, four Uninstall parts, two Nginx parts | Skip | Skip | Skip | Required |
| Ubuntu 26.04 and 24.04, Debian 13 amd64, ARM64 qemu-user | Skip | Skip | Skip | Required |

Scope, identity and Static start independently. Selected Contracts, Regression,
integration and system jobs start after Scope on separate runners. A new commit
cancels older runs of the same PR. Separate groups protect other PRs and each
main push. `CI / Required` recomputes the mode from the event, PR origin and
branch, revisions, diff and applicable trailer, then checks every job result.
Only the skips in the table are allowed. On DPHOME, verify FAST before and
after running [local FULL](OPERATIONS.md#tests) on the final commit, then
push. Before merge the owner verifies complete local evidence on the exact
passing FAST SHA. GitHub cannot attest those results. Codex Cloud uses
hosted FULL without a second local run.

Contracts runs the five non-root bootstrap, preflight, version, runtime
contract and lock scripts on the stock runner. Regression runs root discovery,
the remaining shell cases, transactions and the bootstrap recovery barrier. Static also
runs the CI tests as a regular user. Telemt exercises pin verification, download,
staging, real runtime, evidence parity and standalone conntrack. Lifecycle covers
shared ACME, Fresh, rollback, account cleanup, bootstrap signals and the WEB-link PTY.

| Split suite | Part 1 | Part 2 |
| --- | --- | --- |
| Uninstall standard | 9 Direct and 14 standard | 26 standard |
| Uninstall includes | 5 Direct, 3 standalone, `preserve-legacy-http-includes` and 14 includes | 26 includes |
| Nginx | Shared renewal and Nginx tests, then legacy, webroot, v2.1.7 and v2.1.7-ipv4 | Both v2.1.7 no-Vision profiles, includes, includes-ipv4 and the v1.6.2 Nginx case |

Each Uninstall profile runs all 40 fixture-dependent scenarios, split after
`failure-legacy`. The other 18 create their own Nginx tree or copy a fixed fixture
without reading the selected profile. Their setup, operations and assertions
are identical across profiles, so FULL runs them once. This covers 98 distinct
cases from the original 116 executions. All eight full Nginx profiles exercise
Fresh, idempotence, rollback, ACME and real Nginx. Both scripts still support
a complete run without part selection. Each Nginx part downloads each pinned
source once into process memory, verifies the blob for every profile and
renders separate fixture trees. Local source directories remain per profile.

The two Uninstall part 2 jobs, all three system jobs and ARM64 each run
`update_provenance.py` before using its artifacts. No mutable state crosses
hosted jobs. Separate Ubuntu 24.04 runners host real QEMU/KVM guests in
parallel. Debian uses the official debian:13 image, linux-image-amd64 and
its own signed Debian APT sources over HTTPS without an Ubuntu mirrorlist.
The VM image preinstalls dependencies including Nginx, stream and Certbot.
The boot suite checks preflight and operation with those packages installed.
ARM64 uses an independent qemu-user image.

Hosted dependency steps and system/ARM image builds use the same APT helper.
Static reuses ShellCheck 0.9+ and PyYAML 6+ when available. APT skips index
translations for CI and logs refresh, download and local install separately. Each
network phase allows one native retry and 15-second HTTP/HTTPS I/O timeouts.
Each attempt has a 3-minute wall deadline for index refresh and a separate
5-minute deadline for package download. The single reserve attempt uses the
same deadlines. The two attempts can use up to 16 minutes of network-phase
budget in total, plus shutdown grace and local installation time.
If the primary returns a recognized transport error or reaches a deadline
without a fatal APT diagnostic, one reserve can be tried. The host helper uses
Canonical Archive and Security for direct Ubuntu sources. With a runner
mirrorlist it copies the list and excludes only one positively identified host.
Each attempt uses its own temporary index and archive directories. The reserve
copies both source locations and preserves unrelated entries. Local installation
starts after all packages are downloaded. The Ubuntu archive keyring and stricter
existing limits are preserved. The reserve caps signed security and updates
index ages at 48 and 72 hours respectively in both source formats.
Invalid signatures, expired indexes, hash mismatches and unclassified APT
errors stop the job. System sources are never written.

The QEMU image build reads the mirrorlist referenced by the runner APT
configuration and mounts its validated snapshot as an optional BuildKit secret
alongside the required system CA secret. The temporary image sources offer
only its single regional archive for the primary attempt. After a qualifying
failure identifies that host, the helper fetches fresh indexes and packages
from HTTPS Canonical Archive and Security. A missing runner mirrorlist leaves
the regular image HTTPS sources in use without a regional reserve. The ARM
image retains its existing HTTPS sources and CA mount.

Static runs Bash syntax, ShellCheck, Python syntax, SHA256-pinned actionlint,
offline documentation/pin consistency and CI meta-tests. `tests/suites.json` and
`tests/ci_manifest.py` check complete inventory, unittest discovery, explicit
workflow calls and helper reachability. They do not replace runtime assertions.
The manual **Prepare Release** workflow is checked by the pinned actionlint in
Static. The normal CI workflow does not dispatch it. Regression discovers the
Release Builder unit tests, which use local Git repositories to verify exact
commit/tag resolution, version stamping, asset bytes and cleanup. Bootstrap
fixtures in Regression and Lifecycle exercise latest and exact release
selection, the historical assetless path, asset validation failures and the
cross-major barrier. These tests use offline fixtures. Creating a real tag and
Draft Release, downloading the stored draft assets and publishing a release
are outside ordinary CI coverage. Live VPS and real ACME acceptance are separate.

Upstream keepalive regressions use the existing discovery/Lifecycle/Regression
paths: exact historical/current HTTP templates with both stream formats, explicit
PTY consent/cancel, manifest drift, foreign upstreams, and write/test/reload/health
rollback. Fresh fixtures run Install/Check/Repair/Update delegation on both HTTP
formats; transactions and Uninstall also retain historical HTTP cases. Runtime
and all three boot suites call `nginx_keepalive_fixture.py` against the already
running official Telemt. It verifies TLS plus authenticated WEB sessions through
real Nginx and counts distinct loopback TCP SYNs to port 18080 for the same 192
HTTP requests before/after keepalive. This controlled sequence is not Telegram
iOS traffic, live ACME issuance or evidence about carrier blocking. Captured
credentials and HTTP payloads are never printed.
The same fixture now keeps sixteen independently authenticated WEB sessions
live, sends concurrent uplinks, checks HTTP 503 for a seventeenth, verifies that
existing sessions still work and reuses a released slot. This uses official
Telemt and real HTTPS/Nginx, not a mocked admission response. Source-level config
regressions also preserve the historical eight-session profile as safe tuning.

`tests/contracts.sh` covers the Nginx master-title boundary for the default
launch and exact `-c /etc/nginx/nginx.conf`, plus wrong/suffixed paths, repeated
`-c`, `-p`, invalid MainPID and port-443 ownership. In `tests/update_boot.sh`,
Ubuntu 26.04 starts the real systemd-managed Nginx master with its package
`ExecStart` parameters preserved and the standard explicit `-c`; the production
runtime identity, Fresh Install and Check run against it. Ubuntu 24.04 retains
the stock no-`-c` launch and exercises the same runtime identity path.

Targeted local acceptance on 5 November 2026 used the official Telemt 3.5.16
binary in isolated container/network namespaces. Stock Ubuntu 24.04 Nginx 1.24.0
and Ubuntu 26.04 Nginx 1.28.3 both passed config/TLS/WEB checks and measured
**192 → 1** distinct backend TCP SYNs (**99.48%** reduction) for those same 192
requests. Telemt was not restarted between each pair of measurements. This
complements the owner's production iOS measurement of 681 → 5 over 30 seconds;
it does not reproduce that client workload or establish a link to ISP blocking.
These local containers did not provide real systemd/boot acceptance; the existing
QEMU jobs retain that responsibility.

Supported Telemt: **3.5.18** (fresh Install baseline). Manager 1.1.0 Update selects
the newest verified official stable release by compatibility, without a major/minor
restriction. This inventory describes `.github/workflows/checks.yml`.
R = REAL operation; M = MOCKED/synthetic operation; — = not exercised. R/M means
both occur in the named step. Static unit/config text inspection is not a running
systemd service or a real process capability test. Real filesystem ownership here
means temporary fixture ownership, not ownership of a deployed VPS installation.

| CI step/test | Telemt binary | Telemt process | systemd lifecycle | user/group lifecycle | filesystem ownership | nft/iptables | CAP_NET_ADMIN |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Install tools / runtime PATH | — | — | — | — | — | — | — |
| Bash syntax / ShellCheck | — | — | — | — | — | — | — |
| Parser/unit / `run.sh` | M | M | M | M | R | M | M |
| Fresh / fresh-rollback | M | M | M | M | R | M | M |
| Download integrity | R/M | — | — | — | R | — | — |
| Bootstrap SemVer / preflight | — | — | — | — | R | — | — |
| Private WEB link/root PTY | M (fresh fixture) | M | M | M | R | — | — |
| Fresh account rollback (sudo) | — | — | — | R | R | — | — |
| Pin provenance / upstream | R/M | — | — | — | R | — | — |
| Pinned staging | R | M | M | M | R | M | M |
| Real pinned runtime (sudo/unshare) | R | R | — | — | R | R | R |
| Pin evidence equality | — | — | — | — | — | — | — |
| Manager bootstrap (sudo) | — | — | — | — | R | — | — |
| Version/parser/offline receipt | R/M | — | — | — | R | — | — |
| Managed uninstall/certificate cycle | R/M | M | M | M | R | M | M |
| Universal official provenance (both GNU arches) | R | — | — | — | R | — | — |
| Universal transaction/crash matrix (sudo) | M | M | M | M | R | M | M |
| Bootstrap recovery barrier (sudo) | — | — | — | — | R | — | — |
| Ubuntu 24.04/26.04 and Debian 13 amd64 boot + power cut | R/M | R | R | R | R | R | R |
| ARM64 CLI (qemu-user) | R | R (CLI only) | — | — | R | — | — |
| nf_tables diagnostic bridge | — | — | — | — | — | R | R |
| Writable-state/unit contracts | — | — | — | — | — | — | — |
| Shared/exclusive lock races | — | — | — | — | R | — | — |
| ACME transactions | — | — | M | — | R | — | — |
| Renewal hook/socket/scheduler (sudo) | — | — | M | — | R | — | — |
| Nginx stream/TLS | — | — | — | — | R | — | — |
| Reviewed 3x-ui Fresh topology | — | — | — | — | R | — | — |

| Same CI step/test | listener | HTTP | TLS | Nginx | Certbot | SOCKS | journal/log classifier |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Install tools / runtime PATH | — | — | — | — | — | — | — |
| Bash syntax / ShellCheck | — | — | — | — | — | — | — |
| Parser/unit / `run.sh` | M | M | M | M | M | M | R (synthetic records) |
| Fresh / fresh-rollback | M | M | M | M | M | M | R (mock journal transport) |
| Download integrity | — | — | — | — | — | — | — |
| Bootstrap SemVer / preflight | — | — | — | — | — | — | — |
| Private WEB link/root PTY | — | — | — | — | — | — | — |
| Fresh account rollback (sudo) | — | — | — | — | — | — | — |
| Pin provenance / upstream | — | — | — | — | — | M (config only) | — |
| Pinned staging | M | M | M | M | M | M (config real) | R (mock journal transport) |
| Real pinned runtime (sudo/unshare) | R | R | — | — | — | — | R (actual streams + injected fatal negatives) |
| Pin evidence equality | — | — | — | — | — | — | — |
| Manager bootstrap (sudo) | — | — | — | — | — | — | — |
| Version/parser/offline receipt | — | — | — | — | — | M (config only) | — |
| Managed uninstall/certificate cycle | M | M | R (self-signed) | M | R (local deletion)/M | — | M |
| Universal official provenance (both GNU arches) | — | — | — | — | — | — | — |
| Universal transaction/crash matrix (sudo) | M | M | M | M | — | M | M |
| Bootstrap recovery barrier (sudo) | — | — | — | — | — | — | — |
| Ubuntu 24.04/26.04 and Debian 13 amd64 boot + power cut | R | R | R (self-signed) | R | M (local lineage) | — | R |
| ARM64 CLI (qemu-user) | — | — | — | — | — | R (config only) | — |
| nf_tables diagnostic bridge | — | — | — | — | — | — | R (synthetic WARN containing real diagnostic) |
| Writable-state/unit contracts | — | — | — | — | — | — | — |
| Shared/exclusive lock races | — | — | — | — | — | — | — |
| ACME transactions | M | M | M | M | M | — | — |
| Renewal hook/socket/scheduler (sudo) | M | — | R (self-signed) | M | M (renewal settings) | — | — |
| Nginx stream/TLS | R | R | R (self-signed) | R | — | — | — |
| Reviewed 3x-ui Fresh topology | R | R | R (self-signed) | R | — | — | — |

`upstream.sh`, `staging.sh` and the positive download probe execute the real pinned
binary's version/healthcheck CLI, not a server. Healthcheck with API disabled is
configuration validation. `REAL_CANDIDATE` in fresh means that same boundary only;
readiness, service lifecycle, path health and journal source remain fixtures.
`upstream.sh` also runs strict parser/version regressions with its real verified
3.5.18 binary and unchanged TOML. Complete binary/DATA activation and rollback now
run in the stronger universal root transaction suite and the real boot fixtures;
the previous binary-only shell transaction is no longer production Update.

The runtime step has no mocked helpers, process, socket, HTTP or capability result.
It starts the actual official digest-verified pin with production-generated config
and index in a new network namespace. It checks real namespace identity and kernel
capabilities, real helpers, PID-owned listener, HTTP body, actual merged stdout/
stderr, absent owned chains before startup, measured >=10-second post-readiness
dwell with a second actual listener/HTTP check, and absence of pinned conntrack
reconciliation/retry/shutdown failure fragments. Clean exit and nft/IPv4/IPv6
inspection follow. The existing trusted Update WEB probe also verifies authenticated
bootstrap/session/Hello/uplink replay/close against the current Fresh binary.
These absence assertions are upstream runtime contracts, not
production WARN exceptions. The seven 3.5.10 WARNs remain historical classifier
regressions, not healthy current-pin runtime expectations. Fatal injection tests the
production classifier on captured output; it does not inject a runtime service
crash. The smoke runs as root in the disposable Actions namespace, not as the
production telemt account under the full systemd sandbox. It never proves systemd
hardening or production non-root capability inheritance. Namespace creation or
real helper failure is a hard test failure; no skip/fallback/continue-on-error.

Account rollback uses real temporary user/group creation and deletion in a separate
root fixture. Bootstrap tests real root-owned file identities and atomic paired
manager updates, with release/download/menu fixtures; it never creates releases.
The dependency step runs real conntrack under real systemd default PATH, not a
Telemt service. Contract tests inspect generated TOML/unit text only. Nginx tests
run actual Nginx/TLS/HTTP with a Python origin, not a running Telemt; ACME content
serving there is real, issuance is not performed. SOCKS configuration syntax is
checked by real Telemt healthcheck; actual SOCKS egress is not exercised by CI.

## ACME account selection, reload readiness and rollback

`tests/acme.sh` exercises standalone and webroot issuance with the real planner,
filesystem rollback, token probe logic and certificate validation. Curl, delays,
Nginx/service operations and Certbot issuance are mocked. Lifecycle runs the
standalone suite. Both Nginx parts retain the 3x-ui profile calls.
The Certbot fixture reproduces ambiguous issuance with two accounts and checks
the exact selected ID in both modes. Cases cover registration with email and
consent, automatic use of one account, explicit CLI selection and early refusal
for missing or unknown selections. The CLI requires an explicit choice with
several accounts even when attached to a TTY. Staging and stray account-store
entries are excluded. Fixtures also check refusal when a default Certbot config
enables staging or dry-run. Reusing an owned certificate bypasses issuance even
with two accounts.
`test_ui.py` uses real PTYs for bilingual selection of either account, cancellation,
invalid input and EOF, and checks that existing-account selection omits the
registration prompts and private values.

`probe-reload-ready` returns two HTTP 404 failures before the correct token;
`probe-fail` checks ten failed requests, nine pauses, bounded curl timeouts,
one specific error, no Certbot call and restored Nginx. Wrong-token and
failed-curl-with-correct-token cases preserve the complete success condition.
Retries cover failures of the probe and Certbot. Rollback cases verify that
new directories disappear, a pre-existing empty root keeps its mode, TERM
during issuance or directory creation rolls back, and foreign files and Nginx
configuration bytes are preserved. A foreign file that prevents directory
cleanup leaves the backup and triggers the manual-recovery warning. The suite
checks bilingual diagnostics, the exit code and log location, suppression of
private Certbot output and a single general failure notice. Post-validation and
post-renewal cases retain the issued lineage. The prior unmarked empty-root
compatibility and refusals for files, symlinks, foreign markers and unrelated
directories remain covered.

The tests exercise bounded control flow with mocked delays and a Certbot fixture.
Live Certbot account loading, certificate issuance and renewal, actual Nginx
worker replacement during rollback, and VPS acceptance require separate checks.
`tests/nginx.sh` separately exercises real Nginx and HTTP token serving.

## Owner live acceptance history

CI does not prove complete end-to-end VPS behavior. Successful 0.1.2 live acceptance
on Ubuntu 26.04.1 LTS x86_64 is recorded in the
[technical live acceptance history](CI-COVERAGE.md#owner-live-acceptance-history).
That acceptance used Telemt 3.5.11. Separate owner-run live acceptance of manager
0.1.3 on Ubuntu 26.04.1 LTS x86_64 completed normal managed Update 3.5.11 → 3.5.12:
byte-identical TOML/WEB link and unchanged unit, manifest, managed Nginx, certificate
identity and renewal config; active service with `NRestarts=0`, final `--check` OK
and the same WEB link working from a real Telegram client. The single known
censorship/restart WARN accompanied `errors=0, warnings=1` and passing objective
checks; it is not a new regression or blocker. This is owner-provided live
evidence, separate from CI and its narrower contracts above.
Deployment-specific acceptance must cover the
telemt UID and complete systemd sandbox, actual host netfilter coexistence, restart/
repair and state persistence, real DNS/ACME renewal, public IPv4 TLS routing, real
SOCKS/Telegram egress and native Telegram iOS/Desktop clients. CAP_NET_ADMIN remains
broad network authority. Warnings can accompany operational degradation, so their
counts deserve review even when objective readiness succeeds. Rollback cannot
promise restoration of unrelated external changes or already-issued certificates.

## Managed uninstall and certificate reuse (0.1.2)

`tests/test_uninstall.py` adds read-only reverse-plan byte preservation, changed
or shared stream/vhost refusals, source-hash rechecks, fd/no-follow tree
backup/removal/restore, mount/link refusals and strict certificate-record parsing.
Direct INT/TERM/HUP cleanup checks preserve signal exit codes after successful
rollback and report rollback failures explicitly.
`sudo bash tests/uninstall.sh` runs root-owned temporary fixtures with inert NSS,
service/listener/firewall/issuance boundaries and an explicitly fixture-scoped
ownership scanner. It executes install → uninstall keep certificate → fresh
same-domain Install for standalone and webroot, asserting zero new issuance and
unchanged lineage/key/renewal bytes. Certificate deletion uses the installed real
Certbot CLI with private config/work/log directories and local self-signed
lineages; it never issues against Let's Encrypt.

The same suite checks stopped/near-expiry removal, exact-lineage delete and foreign
lineage/account preservation, deletion failure without Telemt resurrection,
rollback after stop/Nginx/file/account boundaries and a representative TERM,
including legacy certificate-state migration and partial group deletion. A real
process with the managed numeric UID proves refusal without killing that process.
Missing/malformed/unknown manifest, changed vhost/map/unit/drop-in, unsafe link,
ambiguous account, mismatched certificate state/lineage, shared UID files and lock
contention refuse before mutation. A real same-device bind mount is rejected in a
private mount namespace; the focused Python fixture also checks mount-table
handling. Existing bootstrap signal stress, pin/provenance, real
Telemt/nft/HTTP runtime, root account, renewal, topology and all other suites remain.

These orchestration fixtures do not claim live systemd lifecycle, host firewall
coexistence, public ACME issuance/renewal or Telegram client acceptance. The
unchanged separate real runtime/Nginx tests cover their existing narrower
contracts. Cloud root emulation cannot substitute for native root UID/GID checks;
the selected FULL environment must run this suite without skips, fallback or continue-on-error.

The live-runtime race regressions use a synchronous Python child after completed
ownership validation and before service stop. The child proves the service is
still active, then rewrites/creates/deletes files, atomically replaces one and
creates nested directories; its completion gates the transaction without sleeps
or retries. Unknown safe DATA names, including an extra file below `public/`, are
present before planning. A final shutdown write is added after stop. Successful
uninstall verifies the complete `objects-stopped` backup independently; failure
after removal verifies exact stopped-tree bytes/membership/modes/UID/GID, account,
service, Nginx, manifest/link and unchanged certificate.

Focused refusal cases cover pre-stop metadata failure, failed stop, still-active
service, stopped-backup allocation failure, concurrent static/control/index/
certificate/Nginx drift, and actual stopped-tree symlink, hardlink, FIFO, Unix
socket, character/block device, same-device bind mount, unsafe owner/mode/xattr.
They assert no deletion, unchanged runtime, prior service restoration and no
successful-uninstall report. Python tests additionally prohibit pre-stop DATA
enumeration, prove external ownership scans prune DATA, reject a pre-stop ledger
as removal authority and refuse a write after the final stopped snapshot. These
are filesystem/orchestration regressions, not a claim of VPS live acceptance.

## Private WEB link display (0.1.4)

`test_web_link.py` checks canonical URL bytes, supported manifest schema and exact
TOML domain/secret identity without printing random fixture credentials.
`sudo python3 tests/web_link_fixture.py` uses real root ownership, safe private
paths, real PTYs and shared/exclusive locks. It covers the exact seven-entry menu,
read-only file hashes/modes, default ANSI colors, NO_COLOR/TERM=dumb and stdin/stdout/stderr TTY
gates. Missing files, symlinks/hardlinks/FIFO, wrong owner/mode, unsafe ancestors,
malformed URL/manifest and domain/secret mismatch refuse without secret output.

The existing fresh transaction fixture additionally exercises the actual Install
and common presentation under a PTY, with service/certificate/path health mocked:
link output follows ARMED=0, manifest and final health checks; rejected candidates
print no link. CLI Install even on a PTY, and redirected menu Install, report only
the saved private path. Menu provenance is checked separately. Captured PTY output
stays in memory and is never copied into CI diagnostics. The existing noninteractive
fresh-install redaction assertions remain and also forbid any `tg://` output.

## Menu dependency setup follow-up (0.1.4)

`test_safety.py` checks fixed helper refusal reasons, caller locations, secret-safe
malformed TOML/JSON errors and the unchanged Update readiness deadline reason.
`test_dependencies.py` and `fresh.sh` verify Check/Repair skip installed isolation
while retaining release identity checks; `update_transactions.py` rejects a changed
installed binary against its unchanged receipt.
`renewal.sh` covers standalone port warnings, unchanged Install refusals and
near-expiry diagnostics with real certificates and mocked runtime transports.
`uninstall.sh` removes a standalone deployment with occupied port 80;
`update_transactions.py` checks one-day certificate acceptance, pre-stop expiry
validation ordering and expired-certificate refusal. These fixtures do not prove
live ACME renewal or VPS systemd/TLS acceptance.

`test_dependencies.py` runs real main/menu/preflight dependency collection in PTYs
with isolated command files, a mocked immutable platform and a mocked apt-get.
It covers single confirmation, Y/y, decline/default, CLI even on TTY, redirected
output, fixed package deduplication, mandatory executable recheck, apt update and
install failures, unavailable apt, Nginx package consent, Uninstall extras and
post-install conntrack systemd PATH refusal. Platform/action PID equality proves
continuation without a manager restart; no CI package set is changed by these tests.

The native-root WEB-link fixture additionally exercises actual Ubuntu/architecture/
init guards before apt and actual menu Show with conntrack, Nginx, Certbot and
systemd tools absent. The original strict private-file/TTY/color tests remain.
The owner clean Ubuntu finding is recorded in OPERATIONS. Live acceptance of
published v0.1.4 completed dependency installation, fresh Install, menu link
display, real Telegram connection and Check. Mocked apt fixtures themselves do
not claim real-server package installation. Owner acceptance of v0.2.0 is complete (3.5.12 → 3.5.14, real Telegram, final Check OK).

## Universal generation Update (0.2.0)

`test_update_metadata.py` covers double complete pagination (including exact page
multiples), all stable version series, the seven exact historical quarantines,
duplicate/malformed/ambiguous metadata, inventory drift, signed annotated tags,
commit/asset changes and both-architecture archive/sidecar/receipt agreement.
`test_update_protocol.py` checks authenticated Hello/Welcome, session replay,
uplink sequence/ack/replay even without conveyor negotiation, optional conveyor,
bounded idle 204 or Ping/Pong downlink, DELETE and malformed/decoy negatives.
Short WEB retains all session and uplink checks while omitting downlink. HTTP
transport is real for its bounded-header/body cases; protocol responses are fixtures.

`test_update_snapshot.py` uses real temporary files and bounded streaming, including
65 MiB ordinary and 70 MiB sparse files, short reads/writes, concurrent growth/
replacement/membership changes and unsealed partial clones. Root transactions add
real fsync/rename publication, ENOSPC/EIO/inode/block failures, every forward and
rollback intent/result crash boundary, partial metadata/clone/LKG publication,
INT/TERM/HUP, idempotent recovery, CRITICAL/gate refusal and retained root-owned LKG.
Service/API/isolation are explicitly mocked there. Synthetic compatible 4.0.0 and
incompatible/no-op/quota-reset candidates use the same policy as 3.5.13, including
ARM receipt policy; they are not an upstream 4.0.0 runtime claim. Late objective
failures restore full DATA/receipt/binary and prior controls without retries.
Faults include initial permissions, both WEB sessions, changed process and
journal at commit, failed commit publication, route loss, restart failure
and quota loss on restart. Mock time covers slow readiness and the independent
15-second recovery observation. A simulated systemd start budget uses the
generated unit's burst limit. A precheck refusal preserves an unchanged old
process with previous restarts.

Bounded safety regressions distinguish exact manager-owned controls from valid
certificate renewal and foreign firewall/Nginx changes, including pre-stop aborts
and activated-candidate rollback. An endpoint/count fixture proves full inventory
discovery stays pre-downtime and frozen revalidation uses no history enumeration.
Scoped stopped-DATA fsync faults/interruption precede snapshot authority, three
recovery-unit/drop-in publication boundaries remain retryable, and terminal boot
authority survives persistent housekeeping failure while the next mutation and
bootstrap refuse incomplete cleanup. Runtime/bootstrap immutable-key boundaries
and shell/helper manager/baseline constants have mechanical parity regressions.
The existing Ubuntu boot cycle additionally exercises persistent disposable-evidence
cleanup failure across actual COMMITTED and ROLLBACK_COMPLETE reboots, with ordinary
CLI mutation refusal; this adds one focused terminal reboot, not another matrix.

The bootstrap root suite validates terminal receipts/journals, generation/binary/
DATA identity and exact gate contracts without executing the downloaded pair.
Pending, corrupt, unknown-schema and explicit legacy-downgrade cases refuse before
pair staging. The Uninstall suite also runs generation-aware preserve/reinstall,
explicit delete and removal-failure rollback: new receipt/journal/gate controls
are removed or restored, root-normalized LKG stays retained, and fresh same-domain
Install uses the actual verified baseline ELF with zero certificate issuance.

`update_provenance.py` actually queries official GitHub metadata, verifies the
signed 3.5.13 tag, downloads and hashes both GNU archives/sidecars, extracts each
ELF safely and writes schema-1 receipts outside the checkout. The pinned metadata
check shares its step-scoped Actions authentication; local HTTP regressions cover
authorization, redirect isolation, refusals and invalid responses without live negative requests.
It independently verifies the 3.5.12 and 3.5.16 x86_64 baseline archives
and embedded ELF identities. It executes no ELF.

`update_boot.sh` runs offline disposable QEMU guests with Ubuntu 24.04, Ubuntu
26.04 and Debian 13 amd64 with systemd as PID 1. System jobs require KVM via only `/dev/kvm`; there is no
automatic TCG fallback. Preparation reports the Docker and guest image stages,
the failing command description and its exit code. It scans at most the last
16 KiB and 80 lines for fixed error messages. Complete preparation logs stay in
the private runner directory. Guest stage messages are included when Docker
returns. `test_update_boot_diagnostics.py` uses mock commands to verify status
propagation, bounded output and secret suppression.

The guest retains 2 vCPU, 1536 MiB RAM, the same CPU model,
all deadlines and the networkless, capability-restricted container. Each family
exercises the official 3.5.12 baseline and full
3.5.13 Update: exact generated TOML/base unit, real Telemt UID/CAP_NET_ADMIN,
private namespaces/cgroups and strict parser, stopped full-DATA rehearsal/quota
readback, authenticated WEB, PID-owned listener, real local/public-path Nginx TLS/
HTTP and actual journal. Public-path DNS resolves to the guest fixture, not the
Internet. Full WEB runs in precheck and after the controlled live restart.
The two isolated DATA cycles and first live launch use short WEB. There is no
mandatory successful-update dwell. The independent conntrack regression in
`runtime.sh` retains its measured post-readiness observation.
The real Update and power-cut rollback use actual empty baseline quota
`{"last_reset_epoch_secs":0,"users":{}}`, with no synthetic production user.
A separate private CI rehearsal tests a non-empty user with a noncanonical top-level
reset timestamp; canonicalization is accepted while per-user semantics survive.
Focused quota tests reject user disappearance, used_bytes decrease and user reset
changes. All immutable controls and unrelated real firewall state are preserved.

Four hostile compiled ELF probes exercise denied host files/environment/systemd/
network access, a hung version command with detached child, bounded log flooding
and an always-successful fake 4.0.0 healthcheck rejected by the unknown-key negative.
Eleven real unsafe DATA objects include same-device bind mounts, devices, ACL and
capability xattrs. A committed reboot proves the new generation starts through the
exact gate. The host then abruptly kills only the disposable QEMU container during
a second nonterminal Update; the next real boot restores old binary/full DATA/
receipt, verifies restored nonempty file contents, rejects candidate-only data
and proves old health under the real recovery unit. After the terminal rollback
boot, another real 3.5.12 → 3.5.13 update must succeed.

`TWM_UPDATE_TIMING` uses the guest monotonic clock around UpdateEngine.update()
for the receiptless and retry cases. It separates preparation, both stop calls
through first verified process/listener, first checks and final checks through
commit and cleanup. These intervals exclude outer CLI setup and do not measure
client-visible outages. `TWM_RECOVERY_TIMING` measures recovery service start to
the first observed ROLLBACK_COMPLETE on the same boot. The host also times
power cut to verified recovery across the reboot.

Guest transport uses recorded, separately verified official
metadata/artifacts because the guest has no NIC; this does not replace the live
GitHub provenance step. Self-signed certificates/local renewal metadata avoid ACME.

`update_arm.sh` executes the actual official ARM64 3.5.13 ELF under qemu-user for
version, direct/SOCKS config healthcheck and strict unknown-key refusal, with no
network, a read-only image and dropped candidate capabilities. ARM metadata,
downloads, extraction, receipts and synthetic update/rollback policy are covered;
native ARM systemd/runtime acceptance is not claimed.

Every existing safety step remains enabled in FULL. Namespace, cgroup, boot, real-binary
or helper absence fails the job; there is no skip/fallback/continue-on-error.
CI proves these bounded contracts, not real Telegram transport, Internet SOCKS
egress, production Let's Encrypt renewal or owner-host coexistence. The owner completed live acceptance of the existing updater architecture.
Separate owner acceptance of 1.0.0 completed on Ubuntu 26.04 x86_64 after companion
3x-ui Auto Nginx Fresh Install. Existing Let's Encrypt certificate reuse, real
Telegram, CSP-compatible Fake Sites/Service Status, random cover changes and TTY
progress passed. Normal Update 3.5.12 → 3.5.14 completed 150s + 45s acceptance and
preserved TOML, index.html, cover.css and WEB-link bytes. COMMITTED journal and
matching receipt/manager/DATA generations were verified; final Check OK reported
errors=0, warnings=0. These are owner live results, not additional CI claims.


## Original sites v0.3 and retained cover/progress coverage

`test_site_v03.py` compares embedded resources and generated bytes against the
verbatim approved sources for all three themes and deterministic boundary choices.
It checks exact eleven-file ownership, resource corruption and the new origin
contract. `test_cover.py` retains historical HTML/CSS full-DATA Update preservation;
old production generation/rotation APIs are removed. Existing PTY fixtures check
six operations plus exit 0, both languages, CLI and secret-link restrictions.
`test_update_progress.py` retains deadlines and presentation guarantees.

`fresh.sh` tests new origin plus both historical static vhosts through Install,
Check, Repair and Update delegation, without service transport claims. Existing
Fresh failure injection and uninstall rollback inventories include the owned site.
`staging.sh` uses the official binary for strict TOML checks and rejects missing or
corrupt staged sites before issuance. Real namespace `runtime.sh` starts installed
Nginx and official Telemt, then `nginx_keepalive_fixture.py` exercises public HTTPS,
all eleven byte-identical resources/MIME/CSP, HEAD, 405, custom 404, conditional 304
and relative 301. A test-only directory is removed before identity verification.
Authenticated WEB follows ordinary HTTP; existing packet capture compares the same
192 WEB requests with direct and cached upstreams. These are real tests, not mocks.
The existing QEMU jobs run the same HTTP/WEB checks after actual Fresh
Install; historical 3.5.12 → 3.5.13 Update/recovery fixtures remain static_directory.
No new workflow, matrix, framework or dependency is introduced. Real results must
be reported for the exact tested revision; coverage descriptions alone are not PASS.
No external Telegram client, production VPS, live ACME or DPI resistance is claimed.
The current 3X-UI AUTO NGINX recognizes the standard TWPM configurations (confirmed by
the owner on a live server on 2026-11-11); 3x Backup does not replace backing up Telemt's own data.

## Public rebrand and bootstrap transition (1.1.0)

`test_rebrand.py` uses offline repository metadata and real root-owned temporary
launcher fixtures. It covers primary-before-legacy resolution, canonical repository
and release identity refusal, the v1.0.1 launcher upgrade, both public commands,
unsafe/conflicting launcher paths, failed second-wrapper publication and signal
interruption. Current-brand/version assertions run alongside the existing SemVer,
no-candidate-execution and recovery-barrier bootstrap tests. Persistent legacy
paths and markers remain compatibility ABI; the GitHub repository is renamed manually.

## TWPM 2.0 direct HTTPS candidate

All three system jobs run `test_nginx_direct.py` in the offline throwaway boot
image before creating the guest. Real distribution Nginx, curl, local TLS
trust, HTTP-01 token serving and occupied 7444 exercise the stock site, an
implicit default and an explicit default. A local HTTP echo service verifies
the forwarded socket peer with spoofed input. The test compares neighbor
responses and source bytes and checks for a harmless path marker in logs.
Both images serve HTTP-01 and trusted HTTPS on IPv4 and IPv6 loopback,
check HTTP/2 and the forwarded peer, and compare the neighboring and
unknown host responses before and after installation and removal. The
offline systemd guest uses simulated DNS selection with dual-stack Direct
HTTPS on 26.04 and IPv4 on 24.04 for Check, Repair, Update and Uninstall.
These checks do not prove external IPv6 routing or public ACME issuance.
Both images exercise writes, `nginx -t` and reload with only the `conf.d`
directory present. A TLS client offers `h2,http/1.1` for the neighbor and
unknown name before, during and after TWPM, with and without HTTP/2 on the
neighbor. The test waits for the previous workers to exit after each reload
before sampling ALPN, since both generations can accept connections during
the handover. TWPM must negotiate h2. The shared-listener difference on Nginx
1.24 is asserted explicitly in [the direct HTTPS contract](OPERATIONS.md#direct-https).
PTY tests use the real Bash entry points with simulated APT, service actions,
uninstall planner faults and port conflicts. Ordinary files, hidden files and
links under the fixture webroot prevent all APT calls. No live package mirror
or public CA participates in that simulation.

After historical recovery and Fresh SNI checks, the boot guest removes the
installation, restores its package configuration and uses a local webroot
lineage fixture for direct Fresh Install, Check, Repair, equal-version Update
and Uninstall with a real listener on 7444. The guest supplies consent for
starting stopped Nginx with a configured 18081, verifies selection of 18082
and adds a second local wildcard and a later implicit TLS site. Its TLS
response must also serve unknown names after removal. On a server supporting
`http2 on`, the guest simulates a package upgrade with the previous exact
template. Check and Update ownership reject a stale manifest hash and accept
the matching pair. A PTY checks the stored link in
both modes without printing it. DNS and GitHub are offline fixtures.
`update_transactions.py` covers both modes with real files, nonempty DATA,
activation, rollback and crash recovery, simulated releases and services.
`uninstall.sh` also verifies direct retry after failed HTTP-01 and HTTPS
probes, and reinstallation without reissuance. It runs the real Bash
`uninstall_final` with simulated services, late TLS sites, real local Certbot
deletion and a separate similarly named lineage. The shared-resource cases
assert zero deletions for live and archive paths, symlinks, a shared webroot,
an indirect renewal hook and a variable certificate path. The split-directory
case retains ACME in `conf.d` and reuses the certificate when `sites-enabled`
appears. All three images also verify real TLS replies for the neighbor
and an unknown name, with earlier and later implicit defaults and an explicit
default. Faults during the first reload and
after file removal exercise stopped DATA, rollback, menu reentry and retry.
Fresh harnesses expose the two current extension points on private copies of
historical routers. Parser and reverse-plan tests retain original inline cases.
Public ACME, a real VPS and the Telegram client require separate level 2 acceptance.

## Stream include compatibility

`test_nginx_includes.py` runs through existing unittest discovery: pinned PR #93
configuration, inherited map include context, install/idempotence, exact owned
fragment hashes, legacy retention when extension points appear, reverse planning
and byte-identical neighbor preservation, plus partial/changed/duplicate/misplaced
refusals. `three-x-ui.sh` adds the pinned include profiles to the existing
Fresh/rollback/ACME/real-Nginx chain. Both includes parts generate the pinned
profile independently. Running `uninstall.sh` without a selector still executes
both passes sequentially. The real Nginx test delays activation of the
owned SNI include for the same verified TLS refusal/reload/acceptance contract as
legacy. Its origin is a Python fixture; it does not prove real Telegram traffic,
live ACME issuance or production systemd behavior.

`test_nginx_dot.py` covers a foreign DoT server inline and in a separate stream
include for both integration layouts. It checks fresh and repeat plans,
the shared Check/Repair plan, ACME and keepalive plans, byte preservation on
uninstall, and refusal of ambiguous routing, conflicting listeners and
unsupported stream directives. `update_transactions.py` covers certificate
cleanup and an Update transaction with the real Nginx planner and immutable
hashes, using simulated releases and services. A DoT edit can change the
staging snapshot without changing the owned hashes.

`tests/nginx.sh` runs a real `nginx -t` with the DoT include, an ephemeral test
certificate and a loopback port in the Ubuntu 24.04 Nginx job. It exercises TLS
and connection-limit directive loading for that package. DNS-over-TLS traffic,
enforcement of the connection limit and module availability across Ubuntu
packages are outside this test.

## Fresh baseline 3.5.18 and retained 3.5.12 and 3.5.16 state

The existing provenance verifier retains historical 3.5.12 and both 3.5.13 update
artifacts, and separately verifies `fresh-x86_64`/`fresh-aarch64` 3.5.18 signed-tag,
commit, archive/checksum and ELF pins. Native download/strict parser/staging/runtime
scripts follow the current 3.5.18 pin. The existing ARM job checks both historical
3.5.13 and current 3.5.18. No new workflow, matrix or framework is added.

Ubuntu 24.04 also installs the hash-pinned published TWPM 2.0.0 pair with
verified Telemt 3.5.16. The offline bootstrap uses the candidate files in
place of an unpublished release. It verifies state and process continuity
before a real Universal Update to 3.5.18, an equal Update and link verification.

Existing QEMU historical update, rollback and hard-power-loss assertions remain
3.5.12 -> 3.5.13. After completing them, the same disposable guest performs a real
Fresh Install 3.5.18, writes baseline receipt/generation/gate, starts the service,
verifies WEB/Check and repeats Install without changing managed controls.
Equal-version Update on 3.5.18 must preserve the running process and receipt
for both SNI and Direct HTTPS. Only
DNS/GitHub transport is adapted; the certificate is an independently trusted local
fixture. `TWM_FRESH_3518_OK` is required by the host evidence checker.

`test_baseline_versions.py` covers both architectures and both validators, crossed
or unknown identities, exact-hash creation, read-only receiptless recognition and
explicit migration for all three versions. State schemas and historical evidence remain
unchanged. No public VPS, live ACME issuance or real Telegram client result is
implied by these isolated checks.

## Bilingual terminal presentation

`test_ui.py` uses actual PTYs for both language menus, all seven one-shot routes,
Install questions, cancellation/EOF/Ctrl+C, CLI/import silence, color policy and
localized success/refusal/manual-review results. Operation dispatch is mocked;
these tests do not install services. Existing dependency/uninstall PTYs retain
consent/cancellation and no-mutation assertions after language selection.

`web_link_fixture.py` retains root-owned files, exact link/TOML/manifest validation,
all hostile-file negatives and no-secret assertions. Both languages cover warning
and error presentation, color/NO_COLOR/dumb/unknown terminals and committed Fresh
link display. Redirected stdin, stdout or stderr cannot disclose the link. Fresh
service/readiness operations remain mocked; no captured credentials enter reports.

`test_update_progress.py` checks all five Russian stages, versions, absence of
countdowns or renderer sleeps, plain dumb terminals, English redirected
output and real transaction-fixture success/equal-version/rollback/CRITICAL
results. Filesystem journal authority is real; release/service/isolation and
acceptance timing are fixture-controlled. Existing Update and lifecycle suites
remain required. No workflow, matrix, framework or dependency is added.

## Fresh install domains, remnant messages and startup links

`test_public_ip.py` exercises mixed/uppercase domain input through the real prompt
and CLI; the helper domain validator still refuses uppercase. New classes in
`test_safety.py` cover CNAME chains in both dig answers, one matching IPv4,
distinct missing/multiple/mismatching IPv4 errors, usable global AAAA,
mixed/foreign AAAA, unavailable binds and exactly two DNS queries.
DNS, interface inventory and socket binding are simulated. AUTO and LITE
fixtures test both compatible and missing IPv6 SNI listeners. Nginx remnant tests retain refusal and
byte-identical fixtures while checking fixed bilingual reasons without secrets.
Helper reasons remain hidden by the baseline CLI handler until the separate
helper-refusal change is integrated; direct exception assertions prove the reasons.

`test_ui.py` checks existing-file and partial Certbot refusals in both languages,
including paths, backup/manual-review guidance and unchanged files. Services are
mocked. Refusals inside `certificate_renewal_contract` are unchanged.

Generated-config tests accept both the new `[general.links] show = []` and legacy
configuration through `runtime-contract` without rewriting either file. Existing
`runtime.sh` additionally runs official Telemt 3.5.18 with each configuration in
an isolated network namespace: fresh service output must contain no WEB link,
while the legacy positive control must start, serve HTTP and print a link.
Captured stdout/stderr remain private; only fixed results are printed. This
proves real strict parsing and startup behavior, not live journald, ACME or a
Telegram client on a VPS. These additions use existing discovery/integration
entrypoints; no new standalone test or CI job is introduced.
