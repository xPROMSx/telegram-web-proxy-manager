# Operations, security and recovery

[Русская главная](../README.md) | [English front page](../README.en.md) | [Upstream audit](UPSTREAM.md)

This document contains the detailed deployment and trust-boundary material.
Start with the README installation commands. Examples use TEST-NET and example.com.

Supported Telemt: **3.5.18** (fresh Install baseline). Universal Update (introduced in 0.2.0) is
compatibility-driven across all stable SemVer series. See [upstream provenance](UPSTREAM.md) and the
[REAL/MOCKED CI coverage inventory](CI-COVERAGE.md).

Fresh Install sets the WEB user's profile `max_sessions = 16`, keeping
`max_streams = 512` and `max_streams_per_session = 64`. Telemt also enforces
its unchanged process-wide and per-IP limits (defaults 128 and 16). This is a
session ceiling, not a throughput claim. Existing TOML, including profiles with
eight sessions, is preserved by manager bootstrap, Install reruns and Update.

## Secret WEB links in service logs

For installations created before startup link suppression was added, the
`telemt` service journal can contain the full secret WEB link, including after
later restarts. Do not forward complete `journalctl` output to chats or support
requests: anyone with this link can use the proxy. Updating the manager does not
change an existing Telemt configuration.

New installations disable startup link printing with `[general.links]` and
`show = []`. Their service output does not contain the secret WEB link. Use the
manager's terminal menu when you need to view your saved link.

## Nginx requirements

These are **v2.1.0 candidate** instructions. Published v1.3.6 requires an
existing SNI router. The AUTO and LITE menus still pin that release.

Fresh Install selects the route from the active Nginx configuration. On clean
Ubuntu or Debian it checks 80/443 and existing Nginx files before offering the distribution
package with the other missing commands. When Nginx is absent, the distribution
default site could expose existing files under `/var/www/html`. A nonempty
directory (including dotfiles and links) stops the offer before APT. TWPM only
checks for entries and leaves them in place. Review the contents and configure
Nginx yourself if that site needs to stay. An existing Nginx site does not
trigger this package check. Only the menu offers installation or
starting a stopped ordinary service. CLI users run the displayed APT command
themselves. TWPM keeps the package on failure or Uninstall. It leaves APT
sources, firewall policy, nginx.conf and the distribution default site alone.

### Direct HTTPS

An ordinary HTTP configuration needs no stream module, PROXY protocol or 7444.
TCP/443 may be free or served by this Nginx. TWPM uses the last active
standard HTTP wildcard with an existing directory for new files. It creates
no include directory and leaves existing TWPM files at their original paths.
Ubuntu and Debian normally use `sites-enabled/zz-telemt-web-manager.conf`
and `sites-enabled/zz-telemt-web-manager-acme.conf`. With only `conf.d/*.conf`
the standard filenames below apply. The existing explicit or first implicit
default must retain precedence. TWPM checks each new file in its actual
include order, ACME on 80 and HTTPS on 443. A retained ACME file in `conf.d`
stays there when `sites-enabled` becomes available. On reinstall,
`www.example.org.conf` in that directory precedes the new HTTPS file and
can remain the implicit default. A later `zzz-other.conf` would lose that
position. If the new include would take precedence,
review the existing site's default_server setting before retrying.
Use a free hostname with one A record for the public IPv4 of the VPS.
Only Fresh Install checks DNS. In 2.0, AAAA is optional. Every returned IPv6
must be global unicast, assigned to a usable interface on this VPS and
available for a local socket bind. An address in the same subnet alone
does not qualify. Check the provider assignment, `ip -6 addr` and DNS if
these differ. TWPM never assigns addresses or changes DNS or firewall rules.
Allow TCP/80 and TCP/443 for every published family.

When AAAA is present, the direct HTTPS site also listens on `[::]:443`
and the HTTP-01 site on `[::]:80`. The first or explicit default is
preserved independently per family and port. Nginx still connects to
Telemt and the cover origin on IPv4 loopback. Existing installations keep
their exact templates. DNS changes do not migrate a running installation.
Foreign listeners, ambiguous name matching, and broken SNI integration require
manual review. A server name is checked if any of its listeners uses 80 or
443, including `*:80` and `*:443 ssl`. A server without a listen directive
uses 80. A wildcard on a separate local port such as 8080 is unrelated.
The installer never stops a conflicting service.

Nginx terminates TLS and HTTP/2 on 443. Fresh Install tests the per-server
`http2 on` directive in a temporary configuration. On Ubuntu 26.04 with Nginx
1.28.3 the neighbor and unknown name keep their original ALPN. Ubuntu 24.04
with Nginx 1.24.0 needs `listen 443 ssl http2`. On that shared address a client
offering `h2,http/1.1` can also negotiate h2 with an HTTP/1.1 neighbor or
unknown name until TWPM is removed. Site responses and files stay unchanged.
Check and Update verify the installed template and manifest hash even after
a package upgrade. Neither command rewrites the HTTP/2 setting.

Nginx replaces X-Forwarded-For with the
original socket peer (`$realip_remote_addr`) even under inherited RealIP trust.
The same keepalive backend, secret URL log suppression and private site origin
apply. Local and public HTTPS must return the owned index bytes, since during
reload a default site with a valid wildcard certificate could also return 200.
New issuance always uses the manager's HTTP-01 webroot on 80. The exact vhost
and its manifest digest identify the installed route. A missing or changed
file never triggers conversion. Uninstall removes the owned WEB vhost, leaves
7444 alone and preserves the validated certificate, challenge vhost, webroot
and hook by default.

### SNI routing

The manager parses the include tree. New installations require both active
extension points described below. A router requiring edits to a shared file
is supported only for verification and maintenance of historical deployments.
Recognized stream example:

```nginx
map $ssl_preread_server_name $sni_name {
    hostnames;
    panel.example.com www;
    reality.example.com xray;
    default xray;
}
upstream xray { server 127.0.0.1:8443; }
upstream www { server 127.0.0.1:7443; }
server {
    proxy_protocol on;
    set_real_ip_from unix:;
    listen 443;
    listen [::]:443;
    proxy_pass $sni_name;
    ssl_preread on;
}
```

`http` must directly include `conf.d/*.conf` through an absolute or relative path.
The supported profile has one stream context, one SNI map and exactly one
stream server listening on port 443. Exact SNI names, the default route,
upstream selection and the loopback frontend are checked. Other stream servers,
such as a separate DNS-over-TLS listener on 853, are accepted when their listen
addresses are unambiguous and avoid reserved ports. TWPM preserves these
servers, including those in a separate stream include. The stream-level
`limit_conn_zone` directive is accepted. Other directives outside the supported
stream profile and unsupported named upstream options are refused.
Existing routes are preserved. Optional
`hostnames;` may occur once before entries, which must still be exact names.
Only the exact optional `set_real_ip_from unix:;` form is accepted; incoming PROXY
protocol on public listeners is refused. Shared HTTP snippets may be included by
several vhosts. Existing HTTP regex, escaping and `${variable}` forms are preserved;
escaped directive/include/listen names and ambiguous syntax are refused.
Re-running does not duplicate mapping/upstream/vhost. New includes or changes
during staging cause refusal.

XRAY AUTO LITE is another supported neighbor. Its `map $ssl_preread_server_name
$lite_route` uses the same two shared include directories and trusted PROXY
boundary. The reviewed two-server REALITY fallback is accepted under either
`xray` or `lite_reality`, with the same exact loopback primary and backup
parameters; other multi-server upstreams remain refused. LITE's
`lite_xhttp` loopback upstream and TWPM's `twm_frontend` on `127.0.0.1:7444`
remain independent. For ACME conflict checks, a foreign literal `localhost`
vhost is allowed; wildcard and regex server names remain unsupported.

New WEB vhosts keep an HTTP `upstream twpm_web_backend` with the single backend
`127.0.0.1:18080` and `keepalive 32` in the same managed
`conf.d/telemt-web-manager.conf`, before `server`. HTTP/1.1 and the empty Connection
and Upgrade headers allow reuse. The cache holds up to 32 idle connections per
worker; it is not a client/concurrency limit. TLS, PROXY protocol, routing,
timeouts, buffering and logging contracts are unchanged.

Three stream-mode WEB vhost byte templates are recognized, the historical direct
`proxy_pass http://127.0.0.1:18080`, the cached backend, and the cached backend
with the original site server. Each must still match its manifest `nginx_sha256`;
manual edits are not adopted. All work with
inline and include-based stream integration and all lifecycle operations.
Bootstrap only replaces manager files; Check, Repair, Update and CLI `--install`
do not optimize an old vhost automatically.

To enable reuse on an existing installation, launch `telegram-web-proxy-manager`,
select a language and choose **1. Install Telegram proxy** (Russian:
**1. Установить Telegram-прокси**). After full ownership and health checks, the
manager offers keepalive for an exact historical vhost. Confirm explicitly;
cancel/EOF leaves it unchanged, and an optimized installation needs no further
confirmation or writes. Only the owned vhost and manifest hash change. The
existing lock, private backup and rollback protect Nginx validation, reload and
WEB health failures, restoring the previous vhost/manifest without restarting
Telemt. Catchable-signal recovery uses this same rollback; power loss/SIGKILL
remain manual recovery boundaries. Secrets, Telemt DATA and certificates are
not migrated.

Before creating/using the new cache, its name must be absent from all foreign
HTTP definitions and references, including quoted/escaped/case variants. Dynamic
HTTP backend hostnames need manual review because exclusive use cannot be proved;
fixed-host variable ports/query parameters in recognized 3X-UI snippets remain
supported. The historical direct template does not claim the new HTTP name.

New 3X-UI installations can expose `include /etc/nginx/stream-sni.d/*.conf;`
inside the active SNI map and `include /etc/nginx/stream-upstreams.d/*.conf;`
at stream level. With both extension points active, the manager writes only
`telemt-web-manager.conf` in each directory plus its existing HTTPS vhost;
3X-UI stream configuration stays byte-identical. Both shared directories must
already exist with root:root ownership and mode 0755. The manager never creates
or removes them. Directories alone do not select the include format.

Existing exact inline fragments remain inline even after 3X-UI adds the extension
points. Check, Repair and Universal Update verify both formats; Update hashes
the exact owned fragments/files without freezing unrelated 3X-UI configuration.
No automatic migration occurs. Partial, duplicate, mixed or changed owned objects
require manual review. Uninstall removes only the two exact owned include files
(or the original exact inline fragments) and HTTPS vhost, preserving shared
directories and unrelated routes. Certificate cleanup proves core integration is
absent independently of the format; Certbot/ACME ownership rules are unchanged.

Regex/wildcard SNI maps, nested dynamic routing, multiple routers, unknown listen
flags/addresses, a custom `nginx -c` path or any `nginx -p` prefix, occupied
private ports and partial stream integration are not automatically
configured. The standard explicit `-c /etc/nginx/nginx.conf` launch is supported,
as is the default launch without `-c`; the master process, compile-time config
path and port 443 ownership must still match. Unknown setups are not converted
into this example. A domain with AAAA requires an existing `[::]:443`
on the same SNI router. The owned vhost records that requirement under
its manifest digest. The loopback PROXY listener stays on 7444.
Telemt egress remains IPv4. TWPM leaves the router's sockets unchanged.

The frontend trusts PROXY only from loopback, sends one canonical X-Forwarded-For
over HTTP/1.1, disables buffering/retries and uses 90-second timeouts. Public HTTP/2
is enabled. Carrier is `https`, so WebSocket Upgrade is not enabled. Access logging
is disabled; the WEB vhost error log goes to `/dev/null` to keep capability URLs
out of logs. This reduces diagnostics while protecting bearer credentials.

## SOCKS5 and Telegram egress

```bash
/opt/telemt-web-manager/telemt-web-manager.sh --install \
  --domain proxy.example.com --public-ip 203.0.113.10 --socks 127.0.0.1:1080
```

The SOCKS handshake and verified HTTPS connection to `api.telegram.org` use SOCKS5h.
This checks Telegram reachability, not egress geography or every DC. Cloudflare
trace is not used. Xray/3x-ui are optional; their database/configuration and
firewall/UFW are untouched. SOCKS authentication and IPv6 upstream need manual review.

## TLS / Certbot

Manager-associated certificates are found in `/etc/letsencrypt/live/DOMAIN/`. Validation covers
hostname, private key permissions, ownership, safe
Certbot symlinks within archive/DOMAIN and matching public keys. HTTP probes check
TLS trust. Install requires expiry beyond seven days. Reusing an existing
validated TWPM certificate skips ACME account selection and issuance.

For new issuance, both standalone and webroot use the Let's Encrypt production
directory and its standard Certbot account store at
`/etc/letsencrypt/accounts/acme-v02.api.letsencrypt.org/directory/`.
TWPM uses the sole account automatically. With several accounts, the interactive
Install menu lists full account IDs and requires a selection. For command-line
installation with several accounts, supply the full ID of the desired production
account:

```sh
telegram-web-proxy-manager --install \
    --domain proxy.example.com --public-ip 203.0.113.10 --account ACCOUNT_ID
```

Only registration of a new account, when the production store has no accounts,
requires an email and acceptance of the subscriber agreement. Noninteractive
registration uses `--email ADDRESS --agree-tos`. At the interactive agreement
prompt, Enter or Y accepts. An existing account is used without changing its
contacts. Certbot runs noninteractively and validates the selected account.
If a default `cli.ini` enables staging or dry-run, TWPM stops before issuance
and names the file. Those Certbot options can override the production server.

In SNI mode a free port 80 uses standalone HTTP-01 without stopping Nginx. If the port belongs
to the same verified Nginx master/workers, webroot checks supported TCP/80
listeners and exact, non-conflicting server names. Wildcard/regex/dynamic names,
ambiguous sockets and duplicate names are refused. Foreign server bodies
(locations, redirects, Host guards, headers and roots) are preserved and do not
prove TWPM ownership: Nginx selects TWPM's separate exact-name server before
executing another server's body. This includes the HTTP/80 output of
3X-UI `setup_acme_http()` at `994414f54322712ba30fc03af21bee0a2c2c4f5f`.
The complete configuration still must pass real `nginx -t`, reload and the
HTTP-01 token probe; accepting a plan does not certify foreign body syntax.
TWPM uses its own `/var/lib/telemt-web-manager-acme` webroot. The marker
contains the hostname on the first line. Dual-stack webroots have a second
line, `ipv6`, to detect a replaced ACME template even after Uninstall
removes the deployment manifest. IPv4 markers stay unchanged. For SNI installations with or without AAAA, new HTTP-01 sites use
the last available standard HTTP include. A server without `listen` counts
as an IPv4 port 80 site. TWPM refuses a placement that would change the
implicit default before writing the file. Retained sites stay in place. A saved IPv4-only webroot
cannot validate a new AAAA. Review the renewal configuration before retrying.
TWPM leaves the external `/var/www/acme` untouched.
Port-80 runtime/config disagreement also causes refusal, preventing pending
Nginx configuration from invalidating a standalone renewal strategy.

After backup, a separate managed vhost serves `/.well-known/acme-challenge/`
from a root-owned webroot; other requests get 404. `nginx -t` and reload precede
a local challenge-file probe on 127.0.0.1 and, for dual stack, ::1.
Because reload is asynchronous, the probe tries up
to ten times, with a 2-second request timeout and 0.5 seconds between failures
(at most 24.5 seconds for one family or 44.5 seconds for two, plus
execution overhead). Each try requires the exact token through the
requested domain's Host on local HTTP/80 for each configured family.
Probe exhaustion refuses issuance with the ACME-specific error.
Certbot runs `certonly --webroot --webroot-path` and records renewal settings.
TWPM then checks the certificate and renewal contracts. On failure or signal,
the ACME transaction restores tracked files, validates and reloads the previous
Nginx configuration when edited, and removes its newly created empty directories
from `acme-challenge` back up to the ACME root. Pre-existing directories and
foreign files are preserved. An incomplete rollback retains the backup and
reports the path for manual recovery. A certificate and renewal record already
written by Certbot are retained. Successful certificate and renewal validation
commits the persistent vhost/webroot for renewal even if later Telemt installation
fails. A retry accepts an unmarked empty root or only the empty
`.well-known/acme-challenge` directory skeleton left by older versions.
Files, symlinks, other directories or another domain's marker still refuse;
an existing marker for this domain retains its ownership checks. A surviving
Certbot lineage requires the separate recovery procedure below.

Certbot failures report the issuance mode, Certbot exit code and detailed log at
`/var/log/letsencrypt/letsencrypt.log`. The manager reports the webroot rollback
outcome separately. Inspect the detailed log privately.

Check external reachability of 80/443 yourself; firewall rules remain unchanged.
No new cron/timer is created. Installation and `--check` report enabled
`certbot.timer` or `snap.certbot.renew.timer`. If neither is enabled, a WARNING
asks you to verify cron/custom scheduling; this alone does not fail the check.

Every managed installation load validates certificate paths, key/hostname,
renewal settings and the manager deploy hook. Install, including a rerun, refuses
near-expiry certificates; Check completes diagnostics but reports FAILED within
seven days. Update checks that the current certificate has not expired before
stopping the old service and during acceptance. Repair and Uninstall use identity
checks without the seven-day gate. Standalone inspects actual TCP port 80:
`ss -H -ltn 'sport = :80'` includes IPv4/IPv6, wildcard and loopback listeners.
An occupied port refuses Install and warns without blocking Check, Update,
Repair or Uninstall. Socket-inspection failure still refuses. This preserves the
installation contract: [Certbot standalone](https://eff-certbot.readthedocs.io/en/stable/using.html#standalone)
tries IPv6 and IPv4 and can continue if only one bind succeeds, which does not
prove the challenge reaches that socket. Webroot instead requires its verified
Nginx port-80 owner and persistent managed state; it does not require free port 80.

The canonical `/etc/letsencrypt/renewal-hooks/deploy/telemt-web-manager` hook runs
`/usr/sbin/nginx -t`, then `/usr/bin/systemctl reload nginx`. Validation never
executes it: safe ancestors, regular non-symlink file, root ownership, owner execute
permission, no group/other writes or special mode bits, and byte-exact canonical
content are required. Fresh installation creates it transactionally with mode
0750. Missing, changed or unsafe hooks require manual review; check/update/repair
never recreate them. Existing schema-1 manifests remain compatible without new
fields or automatic migration.

For a port conflict, review renewal strategy manually without stopping an
unrelated service automatically. No authenticator, renewal file, hook, Nginx
configuration or firewall is repaired by health checking. After either flow run
`certbot renew --dry-run` on a test VPS.
CI does not perform real ACME issuance.

## Certificate recovery

### Recovering partial Certbot success

If Certbot issued a certificate but post-validation failed, the certificate,
account and renewal file remain. ACME Nginx edits and the ownership marker may
have rolled back. A second install must not report success with broken renewal.
It refuses incomplete state and never deletes/reissues the surviving lineage.

Recovery is deliberately a root administrator decision:

1. Save private backups of the relevant Certbot lineage/renewal file and Nginx
   configuration. Never paste keys or account data into an issue.
2. Inspect the exact authenticator, webroot_path and per-domain map in
   `/etc/letsencrypt/renewal/DOMAIN.conf`. Verify domain, certificate/key, validity
   and the original manager backup/ACME plan. Do not alter an unrelated lineage.
3. If the original manager contract is proven, restore its exact ACME vhost from
   the reviewed plan, its root-owned webroot/challenge directories and domain
   marker. The vhost must match the corresponding `render_acme` template with
   exactly one HTTP include. A backup snapshot taken before creation might not
   contain the new file; the ACME plan records its desired content.
4. Run `nginx -t`, reload and verify local and external HTTP-01 challenge serving.
   Run `certbot renew --dry-run` on the disposable test VPS before retrying install.
5. If ownership/topology cannot be proven, review and repair the renewal strategy
   manually with Certbot. The manager does not automatically adopt a foreign
   certificate or rewrite its renewal parameters.

Do not create a marker merely to bypass refusal. It asserts an independently
reviewed Nginx/webroot contract. Restoring only the PEM files is insufficient.
Existing standalone certificates without a manager manifest are also refused;
this includes a certificate left by a failed standalone first installation.
The manager does not infer ownership from the hostname alone.

## Updates and rollback

```bash
/opt/telemt-web-manager/telemt-web-manager.sh --update
```

Only recognized manager-owned installations are updated. Other existing Telemt
installations require unit/config/topology review, even with the same service
name. Managed TOML edits must retain the supported WEB/runtime contract;
unknown includes/schemas are refused.

Universal Update verifies the newest official stable candidate against the exact
current managed TOML and state, with no major/minor gate. Matching exact versions
still verify provenance and objective health; newer installed versions refuse
downgrade. Custom/non-exact equal-precedence builds refuse. No automatic TOML
migration, Nginx/certificate modification, unmanaged adoption or Reinstall occurs.
See the complete [0.2.0 transaction and recovery contract](#universal-update-020).

Historical manager 0.1.3 acceptance upgraded 3.5.11 to the reviewed 3.5.12 pin.
Generated TOML/unit remain unchanged in 0.2.0: explicit inline control `true`,
tracked mode, default POST carrier and AF_NETLINK are retained. The additional
exact manager-owned systemd drop-in and root recovery unit implement the start gate.

Repair keeps the TOML backup as root:root 0600. A copy with the live
Telemt group outside managed paths would block the Uninstall ownership scan.
Earlier backups are unchanged and require administrator review on conflict.

Fresh Install and Uninstall backups remain under
`/root/telemt-backups/TIMESTAMP.RANDOM/`, 0700. `files.tsv`, `nginx-plan.json` and
`nginx-snapshot/` record prior files and Nginx bytes. They may contain secrets.
Fresh Install/Uninstall power loss, SIGKILL, disk failure and unrelated external
changes retain their manual-recovery boundaries; the durable automatic boot
recovery below applies specifically to Universal Update.

Fresh-install rollback records successful account creation (exact passwd/group
records, UID/GID and home/shell) and created directory device/inode identities in
`fresh-ownership.json` inside the private backup. Critical creation/recording windows
block catchable signals. Existing paths/accounts are never adopted. An unsuccessful
partial useradd is not ownership proof and requires manual recovery.

A failed fresh activation first stops/disables Telemt, verifies that no process has
the recorded UID, validates account/directory identities and refuses mount points
(including same-device bind mounts). It removes/restores tracked files, reloads
systemd and restores Nginx before recursively removing only recorded fresh roots.
Cleanup uses directory file descriptors and O_NOFOLLOW; runtime symlinks are unlinked,
never traversed. Account deletion uses neither force nor recursive-home options;
private-group removal handles userdel already having removed it. Stop, identity,
mount or cleanup failures emit CRITICAL and retain the backup evidence for manual
recovery. Successfully issued certificates and committed manager ACME webroot,
marker, renewal vhost and canonical deploy hook remain outside this cleanup. A clean retry reuses valid
manager-owned webroot certificate state without unnecessary issuance.

## Universal Update (0.2.0)

`--update` still means an existing healthy manager-owned deployment. It does not
implement Reinstall, adoption, automatic configuration migration or a general
rollback UI. The manager takes the same exclusive lock and recovers a pending
transaction before any further mutation. Check and Show use shared locks, remain
offline/read-only and refuse pending/CRITICAL state.

Discovery is fixed to official repository ID `1125007401`, name `telemt/telemt`.
Two complete release enumerations use 100-item pages through a short/empty final
page (at most 100 pages, 180 seconds per enumeration). Inventory drift, duplicate
IDs/tags/JSON keys, malformed new stable versions and equal-precedence ambiguity
refuse. Drafts and prereleases, including SemVer prereleases mislabeled stable,
are excluded. All major/minor series participate; the seven exact historical
malformed records below are the only quarantine:

| Release ID | Tag | Published UTC |
| --- | --- | --- |
| 286377748 | 2.0.0.1 | 2026-02-14T13:29:46Z |
| 285764063 | 1.2.0.2 | 2026-02-12T16:30:28Z |
| 278074445 | 1.1.1.0 | 2026-01-19T23:20:01Z |
| 275857798 | 1.0.3.0 | 2026-01-11T22:02:40Z |
| 274860393 | 1.0.2.0 | 2026-01-07T15:21:06Z |
| 273844763 | 1.0.1.0 | 2026-01-02T16:40:50Z |
| 273320189 | 1.0.0.0 | 2025-12-30T02:32:21Z |

The chosen release is frozen with signed annotated tag/object/commit, GitHub
verification, release identity and both GNU archive/checksum asset identities.
Metadata, API digests, exact single checksum filename/digest, archive hash and
safe one-file extraction must agree before execution. Official HTTPS redirects
are validated before following. The initial freeze supplies both download
identities. After precheck and backup preparation, the last pre-stop check
repeats the double inventory and validates the frozen release, tag and assets.
A newer stable release at this point aborts. Once the restarted candidate
serves traffic, only the frozen identities are checked again before commit.
No GitHub requests run during either planned service interruption.

The root-only schema-1 receipt is
`/var/lib/telemt-web-manager/telemt-release.json`: installed version, repository,
architecture, provenance identities/digests, binary hash/size, manager version,
transaction/generation IDs and timestamps. Generation metadata also binds the
receipt hash and root-owned DATA marker. All controls are regular non-symlink,
single-link root:root 0600 files below root-only 0700 state. A pristine v0.1.4
3.5.12 deployment may migrate under the exclusive lock after embedded binary
hash, running image and managed health are proven. Its reviewed-baseline receipt
honestly leaves unavailable release/tag verification fields null. The same exact-hash recognition covers reviewed 3.5.16 and 3.5.18. Updating the manager pair
does not rewrite receipts/journals or migrate installations. A non-baseline
missing receipt, partial state or custom binary is never adopted.

Private candidate execution, including version/healthcheck, uses a root-controlled
chroot, mount/network/PID namespaces, real Telemt UID/private group, only
CAP_NET_ADMIN and cleared environment. Trusted distribution helpers/libraries are copied;
`ldd` never examines a candidate. Live DATA, certificates, host root/backups and
systemd sockets are inaccessible. A transient cgroup limits memory to 1 GiB,
tasks to 4096, CPU to two cores and lifetime to 180 seconds; disk writes are
limited to 4 MiB/s on the backing device and the actual cgroup limits are checked.
Output and command deadlines are bounded.
Installed compatibility checks for Update and install reruns use separately marked private scratch. Normal
completion reaps it; an exclusive recovery cleans only schema-validated scratch
whose supervisor is dead, after stopping its derived private cgroup. Live or
unmarked/unknown scratch refuses automatic cleanup and needs manual review.
Missing isolation tooling refuses. Both private roots, including the copied
tools and any local origin, are prepared while the old process still serves.
Precheck uses synthetic DATA and exact TOML, including an unknown-key negative,
a real launch and a full authenticated WEB session with downlink. Only after
graceful stop does the second root receive a clone of the sealed DATA. It runs
two launch/shutdown cycles on that copy with quota readback after each.
Both use short WEB sessions with bootstrap, Hello/Welcome, session replay,
uplink ACK/replay and close. Only the optional idle downlink wait is omitted.
There is no fixed delay after a successful check.
Production never seeds synthetic quota: missing/empty old users impose no quota
preservation claim. An existing web-user must retain its reset timestamp and
nondecreasing used_bytes; top-level reset time is derived and may be canonicalized. Only a pristine third clone can become the live candidate generation.

The old service must stop gracefully, with no remaining UID process/cgroup/private
listener or Telemt-owned firewall state. The authoritative complete DATA inventory
is then sealed. Fd/O_NOFOLLOW streaming copies use 1 MiB buffers and preserve bytes,
UID/GID, modes and nanosecond mtime. Bounds are 8 GiB logical data, 100,000 entries,
depth 32 and 16 MiB total path strings. Symlinks/hardlinks, mounts/bind mounts,
special files, setid/sticky/writeable metadata, unexpected owners, xattrs/ACLs/
capabilities and source races refuse. Logical block/inode budgets and a 512 MiB
reserve are checked before downtime and authoritatively after stop; an existing
LKG is never deleted to make space. Private probe/evidence storage additionally
reserves 1 GiB for bounded candidate writes; demands are combined on a shared filesystem.

Fixed private storage is `/var/lib/.telemt-web-manager-update/TRANSACTION/` on the
same DATA filesystem and `/root/telemt-backups/update-TRANSACTION/` for evidence,
both root-only. The old complete DATA is renamed into protected storage; binary,
receipt and sealed inventory are retained. File and parent-directory fsync precede
success markers. A partial clone/index is never an activation rollback point.

Schema-1 `STATE/update-journal.json` durably records intent before mutation and
verified result afterward. Phases are STAGING, PREPARED, OLD_STOPPED,
SNAPSHOT_COMPLETE, CANDIDATE_ACTIVATED, CANDIDATE_RUNNING, COMMITTING, COMMITTED,
ROLLING_BACK, ROLLBACK_COMPLETE and CRITICAL. Paths derive only from fixed layout
and validated transaction IDs, never remote JSON paths. Known mixed old/new
publication gaps can recover; unknown binaries/receipts/generations fail closed.

The exact drop-in `telemt.service.d/50-telemt-web-manager-update.conf` requires and
orders the root `telemt-web-manager-recovery.service` before Telemt, disables forced
kill during a graceful stop, and invokes a read-only root ExecCondition. It allows
only a terminal authoritative generation or a short-lived supervised `/run` permit
binding transaction/generation/binary, boot ID, supervisor PID/starttime and phase.
The recovery service uses Type=notify: restoration precedes READY=1, then supervised
old startup and full health precede ROLLBACK_COMPLETE. It shares the manager lock,
but a live transaction dependency never waits on its own lock-holding supervisor.

Nonterminal recovery restores the original full old DATA, binary and receipt,
reloads systemd and proves old process, WEB, path and current-invocation journal
health with a 15-second observation after full WEB. A pre-stop refusal may
leave the same healthy old invocation running with its original restart count.
Repeated recovery is idempotent, including a crash
after the restarted old process legitimately writes data. COMMITTED is authoritative
and boots the new generation. Catchable INT/TERM/HUP perform rollback; SIGKILL or
power loss is recovered on the next boot/locked mutation. A killed manager can
leave an already-started candidate serving in the same boot until recovery runs.
Failed or ambiguous recovery enters CRITICAL, stops Telemt, closes the gate and
retains evidence. Do not delete the journal/gate or mix binary/data manually;
review the complete receipt, sealed index and backups before root-led recovery.
Disk/fsync failure and external root modifications cannot guarantee recovery.

Activation verifies the exact process image, PID/starttime/invocation, UID/GID,
CAP_NET_ADMIN, cgroup/OOM, restarts, PID-owned listener, current invocation
journal, Nginx, local site, local/public HTTPS and optional SOCKS. Before an
explicit start, the manager asks systemd to clear the Telemt unit's start
counters so recent starts cannot consume the budget for switching and recovery.
The configured limits, restart policy and start gate stay in force. A failed
start is never retried. The 90-second readiness deadline covers activation,
initial /proc races and waiting for the listener. A wrong listener, changed
identity, permission error or failed health check fails immediately.

The first live launch must pass short WEB and a process and journal recheck.
A controlled graceful stop verifies persisted DATA and user quotas before
restart. The second launch must pass full WEB, including the bounded downlink.
After the long probe and provenance check, the manager checks the sealed old
generation, routes, live generation, persisted quotas, managed settings, same
process and current journal again. Success follows those checks immediately.
The former 150-second and 45-second observation windows are gone. An error
first occurring after COMMITTED does not trigger automatic rollback.

Exact byte invariants cover manager-owned TOML, link, base unit, manifest, renewal
hook, certificate ownership record, WEB/ACME vhosts and managed stream fragments.
Certbot may rotate its valid owned lineage: current paths, private-key permissions,
domain/key pairing and renewal ownership are checked, not historical PEM/renewal
bytes. Foreign firewall and unrelated Nginx changes are never restored or flushed;
Telemt-owned firewall cleanup and objective topology/TLS checks remain required.
WARN stays diagnostic; ERROR/FATAL/panic,
malformed log transport or any objective failure blocks commit.

After durable commit, one full old LKG is root-normalized with original restore
metadata retained in the sealed index. The preceding LKG is validated and retired
only afterward, with a durable resumable retirement marker. Historical audit/binary
backups remain. Post-commit cleanup failure reports accepted Update plus an explicit
cleanup warning, never rolls back the accepted generation; it must be resolved
before another mutation. No menu action restores historical LKG.

After graceful stop, every supported DATA file and directory is fsynced through no-follow descriptors
and rechecked before the rollback generation is sealed. Recovery unit publication
precedes the drop-in that activates its dependency. A valid terminal authoritative
generation may boot while housekeeping is pending; cleanup errors stay visible
and block subsequent mutation/bootstrap until resolved.

Fresh Install writes the 3.5.18 baseline receipt/generation/gate in the unchanged schema before
first start. Repair remains conservative. Uninstall removes the exact live update
controls, DATA marker, drop-in and recovery unit, while root-owned retained backups/
LKG and existing certificate policy remain. Account ownership scans stay strict.
The bootstrap parses deployed recovery schemas and candidate declarations as
data, without executing either candidate file. Pending/critical/corrupt state,
unsupported schemas, changed gate contracts and unsafe legacy downgrade refuse
before atomic manager-pair replacement, including explicit downgrade requests.
The existing helper directory may contain only `safety.py` and an optional
root-owned, non-writable-by-others `__pycache__` directory with regular,
single-link, root-owned `safety.cpython-NNN[.opt-1|.opt-2].pyc` cache files.
These are never loaded during bootstrap and are discarded with the old pair
only after successful atomic replacement. Unknown entries, links and unsafe
ownership/permissions still refuse; failed publication restores the old pair
including its cache. No Telemt data or recovery records are migrated.

## Check and repair

`--check` leaves managed configuration/services unchanged. It reports versions,
systemd state, SubState/NRestarts, identity/capabilities, listener, Nginx/HTTP/TLS,
expiry, SOCKS and classifications from the last five minutes of logs. Raw journal
lines are not printed. Root is required; private temporary diagnostics are deleted.
Check and Repair verify installed release hashes and live service health without
running the installed binary in an isolated compatibility check. Helper refusals
name a fixed check or its function and line; other exceptions retain a generic
message without configuration or exception text.
Version reporting is local: manager, receipted installed Telemt and Install baseline
3.5.18. A valid receipted newer version can pass objective health without baseline
equality; no GitHub query is made. A pristine reviewed 3.5.12, 3.5.16 or 3.5.18 can report receipt
migration pending, without mutating it during Check. Pending/CRITICAL Update refuses
read-only Check/Show; a locked mutation performs recovery first. WARN records only
contribute a diagnostic count. ERROR/FATAL and genuine
Rust panic records fail; malformed journal transport or unsafe controls fail closed.
Payload words such as `error=`, `conntrack` or `Permission denied` cannot promote
a WARN. Every line of multiline records is checked for structured fatal prefixes.
The unlevelled upstream `MAESTRO: ` banner is diagnostic and never printed.

Check safely creates/opens the common lock and takes shared flock, including the
first invocation after reboot. Several checks may coexist; mutations take exclusive
flock. Conflicts fail immediately. Symlink/FIFO/hardlink locks and unsafe permissions
are refused. Lock/temp files are operational writes of read-only diagnostics.
Managed webroot installs also verify persistent ACME vhost, marker and renewal settings.

`--repair` checks manifest ownership, unit/vhost hashes, topology and config
healthcheck; backs up; restarts Telemt and reloads valid Nginx. It does not guess
how to reconstruct changed/damaged files. Cert renewal problems, inactive Nginx
and foreign units/drop-ins need manual review.

## Systemd and security

`User=telemt`, `Group=telemt`, only `CAP_NET_ADMIN`; `NoNewPrivileges`,
`ProtectSystem=strict`, `ProtectHome`, private tmp/devices, kernel/control-group
protections, restricted address families/realtime/SUID/namespaces, W^X and personality.
Limits: 65536 descriptors, 4096 tasks, MemoryMax=1G. Review VPS capacity/workload;
external unit edits require review. CAP_NET_ADMIN remains for upstream conntrack
cleanup even in tracked mode. All reviewed baselines require `conntrack` on its PATH;
Ubuntu and Debian provide it in the `conntrack` package. Preflight checks it and the account
creation/deletion tools (`getent`, `useradd`, `userdel`, `groupdel`) before temporary
transaction setup, downloads or ACME. `systemd-path search-binaries-default`
verifies runtime discovery without changing the generated service PATH. Generated
conntrack policy remains inline enabled and tracked. All WARNs are diagnostic;
actual ERROR/FATAL/panic records and objective health failures still fail.
Evidence is in upstream notes.

Fresh TOML sets `general.config_strict = true`, `disable_colors = true`, and
`data_path = /var/lib/telemt`. Colors are disabled for deterministic systemd logs;
existing TOML is never rewritten to add the flag.
Active beobachten and quota state explicitly use `/var/lib/telemt/state`.
Unknown-DC log (disabled), public-IP cache (unused by the reviewed probe),
middle-proxy secret/config caches (middle proxy disabled) and TLS-front cache
(emulation disabled) also point inside `state`. No file logging: stderr goes to
journald. ReadWritePaths remains only `/var/lib/telemt/state`; decoy and remaining
DATA are root-owned. Upstream notes contain the audit table; this is source review,
not a VPS runtime persistence test.

Positional-config ExecStart remains: upstream default Run is already foreground,
without daemonization/PID file. systemd Type=simple controls the process directly;
SIGTERM triggers graceful cleanup/quota save. TimeoutStopSec is 180s because
individual firewall commands can wait 30s. Exceeding the deadline may still kill
the process before persistence completes.

## Tests

Run trusted commits from a clean Linux amd64 checkout. The local runner needs
Git, Python 3 with PyYAML, Bash, `apt-config`, CA certificates, network access
and Docker with BuildKit. Docker must support the required namespaces and
device access. FULL requires working KVM inside Docker for both Ubuntu guests and Debian 13 amd64.

```bash
python3 tools/ci.py fast          # Static, Contracts and Regression
python3 tools/ci.py full          # FAST plus all integration and system jobs
python3 tools/ci.py nginx_1       # One suite by workflow job ID
python3 tools/ci.py static contracts  # Several jobs, one committed source archive
```

Use the same commands on a backup machine. The runner tests the committed
HEAD in disposable environments and reuses Docker build layers. Select a mode
or one or more job IDs. Repeated IDs run once. Each invocation with consumers
verifies official Telemt artifacts once in a new private directory and shares
them read-only. If verification fails, independent jobs finish and consumers
are BLOCKED. The run fails and prints a targeted retry command.
No personal GitHub token is required. Repeated FULL runs can hit the anonymous
GitHub API limit. A failure reports the suite, exit status and private log in
`~/.cache`. Keep these logs off the PR. Fix the cause before rerunning.
For example, to repeat just two affected parts, run
`python3 tools/ci.py uninstall_standard_2 uninstall_includes_2`.
A partial run proves only its listed jobs. Before merge, compare both summaries
and count earlier passes only for the same HEAD and unchanged relevant inputs.
Record the reason for the retry and verify every required job has passed.
Only the Lifecycle PTY fixture gets a temporary `/run/systemd/system` directory
for its simulated init facts. All real systemd checks require KVM.

Codex chooses the route after targeted tests and before opening or updating
a Draft PR. Use the intended branch and a clean checkout. On DPHOME prepare
the final commit with `git commit -m "…" --trailer "TWPM-CI: local"`.
This covers product, tests, CI and project rules even on a `full/` branch.
In Codex Cloud or when a full local run is unavailable, deliberately choose
`--trailer "TWPM-CI: github"` or use a `full/` branch without a trailer.
Only the final commit counts. Eligible documentation on a regular branch
needs no trailer.

Before publishing an internal PR to main, check the actual mode. Fetch the
current base, verify the intended branch and confirm the working tree is clean.

```bash
git fetch origin main
git status --short --branch
git rev-parse HEAD
CI_EVENT=pull_request CI_INTERNAL=true CI_BRANCH="$(git branch --show-current)" \
  CI_BASE="$(git rev-parse origin/main)" CI_HEAD="$(git rev-parse HEAD)" \
  python3 tests/ci_plan.py classify
```

Stop if classification fails or the printed mode differs from the intended
[CI route](CI-COVERAGE.md#ci-jobs-and-scope). A zero exit alone is insufficient.

1. If the internal PR selects FAST, run `python3 tools/ci.py full` once on that SHA. It already
   includes local fast. Record the SHA, every job result and the timings.
   Resolve failures before pushing, using the targeted retries above for
   infrastructure failures. Never switch to hosted FULL automatically.
2. Recheck the base, clean HEAD and predicted mode immediately before push.
   Revalidate a changed HEAD. After local FULL only GitHub FAST should run.
   For the cloud route publish the final commit for hosted FULL without a
   second local FULL. External PRs require hosted FULL.
3. Wait for the selected jobs and CI / Required. Before merge, the owner
   matches the local FULL evidence to the exact FAST PR HEAD. Neither GitHub
   nor the trailer verifies local execution. DOCS_ONLY and hosted FULL need
   no local FULL evidence. After merge, main runs FAST with Regression for
   non-documentation changes. See [merge requirements](../AGENTS.md#ci-scope).

Fixtures use TEST-NET/example.com, no production credentials. Secrets are generated
only in temporary environments and never printed. Ubuntu 24.04 CI uses real Nginx
stream/PROXY/TLS and canonical X-Forwarded-For. Fixtures do not replace live acceptance.
Successful 0.1.2 acceptance on Ubuntu 26.04.1 LTS x86_64 is recorded in the
[technical live acceptance history](CI-COVERAGE.md#owner-live-acceptance-history);
it does not establish arm64 or all Telegram client/topology combinations.
That history covers Telemt 3.5.11. Separate owner-run live acceptance of the exact
PR #6 manager 0.1.3 files completed on Ubuntu 26.04.1 LTS x86_64: normal
`telemt-web-manager --update` upgraded managed 3.5.11 to 3.5.12 with exit code 0.
TOML and WEB link were byte-identical; unit, manifest, managed Nginx, Certbot renewal
config and certificate serial/fingerprint/public key were unchanged. The service
remained active/running with `NRestarts=0`, effective CAP_NET_ADMIN and a PID-owned
listener. Local/public Nginx/TLS/HTTP checks and final `--check` passed; the same
WEB link worked from a real Telegram client. Current-invocation logs reported
`errors=0, warnings=1`: the single known `config reload: censorship settings changed; restart required` WARN accompanied `Check result: OK`, not a new regression or
release blocker. This pin update alone does not require a reboot. No Reinstall
operation is introduced; this acceptance does not establish all deployment combinations.

The reviewed xPROMSx/3x-ui-auto-nginx Fresh Install script is downloaded at commit
`59ff07f3bfeaf4b33bc5d803dfe9a3334ab8c1fd` (blob
`c19f7c2116adf41dcc7509fd47ecf2c64f5c1c81`); Nginx heredocs are rendered with
inert values. The installer is never executed. Supported order is 3x-ui Fresh
Install → manager Install. A deliberate destructive 3x-ui full rebuild requires
Telemt installation/integration again; patcher reruns are not a mandatory contract.
Tests cover mocked full install, idempotence, byte-for-byte rollback and real
Nginx/TLS/PROXY/XFF over IPv4/IPv6. Minimal fixtures cover unsafe variants/include
cycles. Real Nginx checks ACME challenges/404 and preserved HTTP redirects. Python
checks traversal/hardlink/symlink/duplicate archives and unsafe ancestors.
Downloads/members are limited to 128 MiB; extraction timeout is 60s.

Parsing/snapshot checks cannot exclude an external root editor: do not edit configs
during installation. Symlink/write-permission checks protect against unprivileged
substitution; the root administrator remains the trust boundary.

## Manual recovery and removal

Save a private backup and inspect `files.tsv`. Stop Telemt; restore a root-owned
executable binary. Restore TOML deliberately from the matching backup (root:telemt,
0640). After unit restoration run `systemctl daemon-reload`. Always run `nginx -t`
before reload.

Manager 0.1.2 provides [transactional managed uninstall](#managed-uninstall):
`--uninstall --confirm-uninstall` preserves the certificate by default.
Manual recovery remains necessary for unsafe/ambiguous ownership or incomplete
rollback; automatic adoption/removal of an unmanaged deployment is refused.
After reviewing ownership and dependencies, manual removal requires stopping
and disabling Telemt, removing only its proven owned files and exact SNI
entry/`twm_frontend`, and validating/reloading Nginx. Preserve unrelated routes,
certs, x-ui DB, firewall and backups. Remove the `telemt` account only after
confirming nothing else uses it.
If the certificate is still needed, retain persistent ACME vhost/webroot/hook or
first move renewal to another strategy. Removing them can break renewal.
Certificate deletion requires the explicit managed-uninstall option
`--delete-certificate`; never delete Certbot objects blindly.

Failed fresh installs remove only transaction-owned Telemt directories/accounts
after service, identity and mount checks. Committed certificates and ACME renewal
state remain. Unsafe or incomplete rollback emits CRITICAL and retains the private
ownership journal/backups; inspect them before manual recovery or retry.

## Live acceptance fixes: MIME data and release compatibility

A normal Ubuntu nginx.conf includes mime.types. Earlier real-Nginx tests used a
synthetic main config without this include: upstream heredocs were covered but
package-owned configuration was omitted. CI now copies the installed package's
actual mime.types bytes into each isolated trusted Nginx tree, parses both plans,
asserts its snapshot hash, then runs real Nginx with it, including the pinned
xPROMSx/3x-ui-auto-nginx Fresh Install topology. No production config or include trust expansion is needed.

The parser marks flat types{} entries as data records. Generic directive traversal
and include expansion cannot see them as listen/server_name/include/etc. Ordinary
directive-name restrictions and map{} grammar are retained. Nested MIME blocks
are refused. Every included source still participates in integrity snapshots.

Fresh install downloads the pinned official archive from GitHub Releases. On HTTP
5xx it attempts the same pinned asset through GitHub's official release-asset
REST API, using fixed release asset IDs and the same mandatory SHA256 check.
If both routes fail, it reports the external download problem before any installation
changes. Non-5xx failures and incorrect digests are rejected without fallback.
Fresh install verifies the embedded digest, archive and exact
binary version before constructing a private, usable compatibility filesystem under
`$TMP/compat-data`: `state`, `public` and the same immutable `public/index.html`
used in production. One parameterized TOML generator and one decoy writer create
both stages. Only the data-root prefix changes; secret, hostname, listener,
upstream and every other setting stay identical.

The pre-certificate candidate contract takes its expected data root explicitly.
Semantic WEB/write-path checks, positive healthcheck and unknown-key rejection
run on private copies, with hash checks rejecting mutation. Production paths,
accounts, unit, manifest and permanent WEB integration are not created at this
stage. Only a compatible staged candidate can reach Certbot. After certificate
issuance and transaction setup, real managed directories/index and final TOML
are created. The same candidate validates the exact final config on private
copies before binary activation, followed by readiness, path and journal checks.
Temporary data is removed by normal cleanup. Post-issuance certificate retention
and rollback policy is unchanged.

The v0.1.0 coverage gap was the combination of a real binary and fresh ordering:
`upstream.sh` pre-created DATA/public/index.html, while `fresh.sh` mocked healthcheck.
`staging.sh` now verifies the official pinned 3.5.18 digest and runs the actual
binary through fresh orchestration in direct and SOCKS modes. It proves the old
absent-directory state and a missing index fail, usable staging succeeds, strict
unknown keys fail, final paths never contain staging, config semantics match,
and incompatible/missing-decoy candidates never reach even the mocked Certbot
boundary. OS/account/systemd/ACME actions remain fixtures; this is not live issuance.

Universal Update validates the installed receipt/runtime and the newest stable
official candidate, with full old-generation rollback. Config, base unit, certificate
and Nginx are not migrated. Compatibility is tested, never inferred from a future
version number. The separate Install-baseline runtime smoke
starts the exact pin with real Linux helpers and CAP_NET_ADMIN in a separate
network namespace. It first proves owned chains absent, verifies process-owned
listener/HTTP index again after a measured >=10-second dwell, and refuses pinned
conntrack reconciliation/retry/shutdown failure fragments in actual captured logs.
Production WARN classification stays generic; the seven 3.5.10 WARN records remain
historical regression input. Fatal classifier negatives, clean shutdown and
firewall state checks remain. It does not start
systemd or perform ACME issuance. See the coverage inventory for every CI step.

## Manager bootstrap

`install.sh` installs only the Telegram Web Proxy Manager program pair and two
validated launchers: `telegram-web-proxy-manager` (canonical) and
`telemt-web-manager` (compatibility). Both execute the same fixed pair.
It first queries `xPROMSx/telegram-web-proxy-manager`. Only an actual HTTP 404
allows fallback to `xPROMSx/telemt-web-manager`. Canonical repository metadata must
identify the fixed repository ID 1398514078 and owner ID 102687702, one of those two
exact names and matching GitHub URL, and a public, non-fork, active repository.
Network errors, rate limits and malformed or foreign metadata cause refusal.

Ordinary installation selects the latest stable published release through the
official Releases API. It verifies release identity and publication metadata
and resolves the release tag through official Git objects to the exact commit.
It requires `telemt-web-manager.sh`, `safety.py` and `SHA256SUMS`. Each asset has
a unique ID, a bounded and matching size and an official GitHub release URL.
Downloads and redirects use verified HTTPS. The installer checks the strict
two-entry checksum file and any asset digest supplied by GitHub. The two
programs must pass static validation and match the release tag exactly.
Completion prints the verified pair version and the tag's commit SHA.

`--version v1.3.6` selects only the named published release. Historical explicit
prereleases remain supported. For an explicit tag whose SemVer core is below
v1.3.6, an empty asset list permits downloading the pair from that exact
immutable tag commit, with the same static tag/version check. A partial or
invalid asset set fails for every release. From v1.3.6 onward, assets are
mandatory even with `--version`. Ordinary installation fails closed on any
release or download error. In particular, while latest is the assetless
v1.3.5, it refuses until v1.3.6 is published. The quick command still fetches the
bootstrap script itself from main.

Manager installation is independent of Telemt's fixed 3.5.18 Fresh Install
baseline and of Universal Update. It preserves existing receipts, journal,
generation and LKG records.

Bootstrap requires root, Bash, Python 3.11+, curl, trusted CA certificates
and the standard coreutils commands. On a minimal Debian 13 amd64 system
with systemd, install any missing bootstrap prerequisites from the distribution
before using the README command. The menu can then install missing proxy tools.
No packages, firewall, Telemt configuration,
Nginx, Certbot, Xray or release/tag are changed. Validate both files first, then
take the same exclusive lock used by the manager. Root-owned safe ancestors,
non-symlink regular files, a recognized two-file existing installation, no extra
files, and absent or exact fixed wrappers for both launcher paths are required. An unrelated
`/opt/telemt-web-manager`, `/usr/local/bin/telemt-web-manager` or
`/usr/local/bin/telegram-web-proxy-manager` causes refusal.
Manual two-file installations from previous manager versions can be updated;
modified layouts require manual review. Under the exclusive lock, the canonical
installed manager is read as UTF-8 text; only one exact unquoted
`readonly SCRIPT_VERSION=MAJOR.MINOR.PATCH...` declaration immediately after the
fixed generated prologue is accepted. Missing,
malformed, duplicate or ambiguous declarations fail closed, including for explicit
updates. No installed shell content is sourced, evaluated or executed.
Under the shared lock and after the recovery barrier, the installer compares
the installed and candidate SemVer. A different major is refused before
installation staging for both ordinary and explicit selection. To switch
majors, close other manager sessions and complete the supported Uninstall.
Then remove the retained, verified manager program directory
`/opt/telemt-web-manager` and its two launchers under `/usr/local/bin` before
performing a clean installation.
The new installation receives a new connection link. Telemt DATA, the old
secret and the old connection link do not migrate across majors. Within a
major, ordinary installation refuses a downgrade and `--version` permits an
intentional downgrade subject to the same validation and rollback safeguards.
Equal versions can reinstall.

The validated pair is staged beside `/opt/telemt-web-manager`. Linux `renameat2`
exchanges whole directories atomically for updates; a fresh directory is renamed
atomically. Launcher commit failure restores the old complete pair (or removes
the new pair on a fresh install). If the reverse exchange itself fails, retain
the previous pair's staging directory and report its path for manual recovery;
never delete the sole recoverable previous pair. Catchable signals are blocked
across this short commit window; cleanup deletes only disposable transaction stages.
Interrupted metadata/download operations also clean their private temporary files. Unsupported exchange,
unsafe lock, active manager or write failure causes refusal. Power loss/SIGKILL
and concurrent root edits remain manual recovery boundaries. Both installed
files and directories are root:root, script/launcher 0755 and helper 0644.
Both launchers execute the fixed manager path and forward arguments. Existing
wrappers are preserved; missing wrappers are staged before the pair exchange.
If publication of either wrapper fails, newly published wrappers are removed and
the previous pair is restored. Internal install/state/lock paths, Nginx files,
ACME markers, deploy hook and recovery identities deliberately retain their legacy
names; no persistent-state migration is performed.

Rerun the quick command to update manager files without changing the managed
Telemt deployment. `--update` inside the manager instead updates Telemt. Close existing idle menus before updating; the lock excludes manager actions,
not an idle menu that has already loaded older shell functions. On a TTY
bootstrap launches the menu after releasing its lock; noninteractive use or
`--no-start` only installs the program files. CI uses root-owned temporary paths,
release/download fixtures and a fake menu, including a failure injected after
directory exchange; no production paths or release operations are tested.

### Switching from 1.x to 2.0

Close all manager sessions and take a
private backup. Use item 6 of the installed 1.x manager and confirm
`UNINSTALL`. Resolve any recovery errors before proceeding. Keeping an owned
certificate for the same domain can avoid another issuance when renewal is
compatible. A standalone lineage needs port 80 free and an SNI router.
Direct HTTPS requires TWPM webroot renewal. For a switch from standalone,
plan a new issuance and use the explicit owned-certificate deletion option
during 1.x Uninstall only if you intend to discard the old certificate.

Verify the installed pair against the matching official release, and check
that the two regular root-owned launchers only execute that pair. Inspect
`/opt/telemt-web-manager` for unexpected content. Stop on any mismatch.
Remove only the verified `telemt-web-manager.sh` and `lib/safety.py` there,
the empty program directories and both verified launchers
`/usr/local/bin/telegram-web-proxy-manager` and `/usr/local/bin/telemt-web-manager`.
Review any Python cache separately. Leave state, certificates and backups
alone. Run the official installer directly with
`--version v2.0.0`, then choose item 1. DATA, the secret and the old link
do not transfer. The installer refuses in-place major changes in both directions.

### Prepare Release

The frozen 1.x pair uses `1.3.6`. The current candidate uses `2.1.0`. Keep
`SCRIPT_VERSION` and `UPDATE_MANAGER_VERSION` synchronized. The menu displays
`SCRIPT_VERSION`. Future development sources may use matching `(dev)` fields.
The offline Builder reads both program files from one exact Git commit and
verifies that the tag resolves to it. It accepts a pair already at the target
version or stamps matching `(dev)` fields in the output copies. It writes the
two program files and `SHA256SUMS` to a new directory.

With separate owner approval, dispatch **Prepare Release** on official
`main` with an exact stable tag. It checks that main still points to the
dispatched commit and that the tag and release are absent. It creates the tag,
builds the pair, uploads a Draft Release with empty notes, then verifies
the draft metadata, downloads its three assets and compares their bytes and
checksums. Publication requires a separate owner action. If preparation stops
after tag creation, use the reported step and confirmed artifact details to
inspect the partial result before deciding how to recover.

Before publication, run `bash tests/bootstrap_versions.sh --release-tag vX.Y.Z`
against the existing target tag. This rebuilds the pair from the exact tagged
commit and verifies both versions and checksums. Publication also requires
Level 2 acceptance on a clean, authorized VPS using a separately agreed method
to install the draft candidate. Bootstrap itself only consumes published
releases.

## Advanced / manual installation

Review a trusted checkout (use the reviewed PR commit for an unpublished PR) and install both
files. This path does not install the convenient launcher:

```bash
git clone https://github.com/xPROMSx/telegram-web-proxy-manager.git
cd telegram-web-proxy-manager
bash -n telemt-web-manager.sh
shellcheck telemt-web-manager.sh
install -d -m 0755 /opt/telemt-web-manager/lib
install -m 0755 telemt-web-manager.sh /opt/telemt-web-manager/
install -m 0644 lib/safety.py /opt/telemt-web-manager/lib/
/opt/telemt-web-manager/telemt-web-manager.sh
```

Keep the installation root-owned and unwritable by others. Menu actions may offer
missing tool packages after confirmation; CLI users install them manually without
replacing the working Nginx stack. Manual development tooling example:

```bash
apt-get update
apt-get install git shellcheck bash python3 curl ca-certificates tar openssl jq \
  dnsutils util-linux iproute2 coreutils libc-bin passwd findutils mawk grep sed diffutils \
  certbot iptables nftables conntrack
```

On a clean package Nginx, stream usually needs `libnginx-mod-stream`; match modules
to the installed Nginx and verify `nginx -t`. The manager checks dependencies.
Bootstrap options: `--version v0.1.1` selects a published release; `--no-start`
suppresses the menu. See [manager bootstrap](#manager-bootstrap).

## Missing distribution tools (0.1.4)

After selecting a menu action, missing tool commands and their fixed distribution
packages are listed together. One `Install missing packages now? [Y/n]` prompt
accepts Enter or Y/y; other answers and read failures decline. With that
confirmation, apt-get updates metadata and installs only the listed, deduplicated
requested packages with `--no-install-recommends` and
`DEBIAN_FRONTEND=noninteractive`; normal required package dependencies remain apt's
responsibility. Executables are rechecked, including Python tomllib and conntrack
on systemd's default PATH, before the selected action continues in the same process.
No apt operation occurs when tools are present or confirmation is declined.
Update/install failure or unresolved commands prevents the manager action.

Explicit CLI actions never offer/install packages, even on a TTY. Missing tools
produce a manual command, for example:

```bash
apt-get update && apt-get install -y --no-install-recommends conntrack
```

Root, Bash 5+, active systemd, and either Ubuntu 24.04/26.04 (x86_64 or ARM64)
or Debian 13 amd64 (x86_64) must be proven before an apt offer. Existing systemctl/systemd-path/journalctl and
a supported OS remain prerequisites. Only Install offers a missing Nginx.
No init system, Xray/SOCKS/WARP, repositories or firewall are provisioned.
Show current WEB link checks only python3, flock and stat; with those present it
retains its no-service/no-certificate-health path. If one is missing, any package
offer additionally requires the immutable platform validation.

| Commands | Fixed distribution package |
| --- | --- |
| nginx (Install only) | nginx with `--no-remove` |
| curl / tar / openssl / jq / python3 / certbot | corresponding same-name package |
| dig | dnsutils |
| flock, unshare, setpriv, mount | util-linux |
| ss, ip | iproute2 |
| iptables, ip6tables, iptables-save, ip6tables-save | iptables |
| nft / conntrack | nftables / conntrack |
| getent, ldd (trusted distribution helpers only, never a candidate) | libc-bin |
| useradd, userdel, groupadd, groupdel | passwd |
| find | findutils |
| awk / grep / sed / cmp | mawk / grep / sed / diffutils |
| cat, chmod, chown, chroot, cp, cut, date, dirname, id, install, mktemp, mv, readlink, rm, rmdir, sha256sum, sleep, stat, timeout, tr, uname, wc | coreutils |

Install/Update/Check/Repair retain the shared tool prerequisites; Uninstall also
checks groupadd, find and IPv4/IPv6 save commands before mutation. Archive tar is
retained from the prior declared prerequisites; safe extraction itself is Python.
Check, Repair and Uninstall do not require unshare, setpriv, chroot or ldd;
Install and Update retain these isolation prerequisites.
Git and ShellCheck in the manual development example are not manager auto-install
targets. Package names never come from user input or external release data.

Owner acceptance of v0.1.4 completed on clean Ubuntu 26.04.1 LTS: missing tool
installation through the manager, fresh Install, Show current WEB link, real
Telegram client use and final Check OK. That historical acceptance does not cover
Universal Update 0.2.0. Its separate owner acceptance is now complete: baseline 3.5.12,
real automatic Update to 3.5.14, Telegram WEB, 150s + 45s acceptance, controlled restart,
COMMITTED metadata and final Check OK. Separate 1.0.0 cover/UI acceptance is also
complete; the exact candidate and results are recorded below.

## Co-located 3x-ui Backup/Restore

Актуальный 3X-UI AUTO NGINX распознаёт штатные конфигурации TWPM; владелец
подтвердил это на живом сервере 2026-11-11. Backup 3x не заменяет резервное
копирование данных самого Telemt и восстановление собственного DATA/recovery TWPM.
Проекты не имеют общего lock или общего механизма аварийного восстановления.
Debian 13 support in TWPM does not extend the supported platforms of other projects.

## Current WEB link (manager 0.1.4)

The no-argument manager first asks `1. English / 2. Русский / 0. Exit / Выход`.
The selected language applies to this single menu action and is never saved.
The main menu has the same six actions in both languages, with Exit at 0:

```text
1. Install Telegram proxy
2. Update Telemt
3. Check status
4. Check and restart services
5. Show connection link
6. Uninstall Telegram proxy
0. Exit
```

Russian main menu:

```text
1. Установить Telegram-прокси
2. Обновить Telemt
3. Проверить состояние
4. Проверить и перезапустить службы
5. Показать ссылку подключения
6. Удалить Telegram-прокси
0. Выход
```

The bilingual VPS PREMIUM MANAGER link appears only under this menu.
Displaying the block makes no network request.

Menu invocation requires terminal stdin/stdout. Invalid input, EOF and Ctrl+C do
not start an operation. There is no operation loop: completion returns control
to the caller, including a 3X-UI menu. Explicit CLI flags keep English output,
without language selection; sourcing Bash or importing Python starts no UI.
Machine values and external technical diagnostics are not translated. Errors and
results have localized summaries; the existing manual-review and rollback evidence
remains visible. No public flags, locale files or persisted preferences are added.

Item 5 uses a shared manager lock and reads the existing private
`/var/lib/telemt-web-manager/web-link.txt` (root, 0600). It validates safe paths,
root ownership/modes, the schema-1 manifest and the exact single-line URL against
the managed TOML domain and web-user secret. It does not require service or
certificate health, mutate state, regenerate a secret or repair a missing link.
Unsafe/missing/mismatched state fails without printing credentials.

The link is a bearer secret; store it privately. Input, stdout and stderr must all be
interactive terminals; redirecting either output stream refuses secret display. The same presentation follows a committed fresh Install
selected from the menu, never a CLI `--install` or failed/rolled-back Install.
Redirected/unattended Install reports the saved path only. Colors require stdout
TTY and are disabled by any `NO_COLOR`, empty/unknown TERM or `TERM=dumb`. No public CLI prints
the secret. Config, journals and backups also require secret-safe handling.

## Managed uninstall

Managed uninstall was introduced in 0.1.2 as `--uninstall --confirm-uninstall`.
Historically the 1.0.0 menu used Uninstall at 7 and Exit at 8; the current bilingual menu keeps Uninstall at 6 and Exit at 0.
The interactive confirmation is the exact word `UNINSTALL`;
only then is certificate deletion offered with default N. `--delete-certificate`
requires both uninstall and explicit confirmation. This removes Telemt, not the
manager, and does not adopt or replace manual/unmanaged installations.

A failed or unreadable Nginx plan or an unknown mode stops both entry points
before confirmation, backup or service stop. Ownership validation is separate
from the normal installation health loader.
The complete schema-1 manifest, exact generated base unit with only the approved
manager update gate/drop-in where installed, exact WEB
vhost and any required SNI map/upstream, managed configuration/link, safe exclusive roots and exact
private UID/GID are required. Unknown schema, links/hardlinks, mounted managed
roots, changed entries, shared account ownership or supplementary groups refuse
before destructive mutation. A stopped/failed Telemt service or near-expiry
certificate is removable; certificate identity/key/renewal ownership and a valid,
recognized active Nginx remain required. No arbitrary firewall rule deletion is
performed. Residual Telemt-named firewall state after stop causes rollback and
manual review.

The exclusive manager lock covers the transaction. Before stop, the canonical
root-only backup durably records binary/TOML/unit/manifest/link, static DATA
anchors (including `public/index.html`), root identities, Nginx sources/edit plan,
account UID/GID, certificate ownership and prior enabled/active state. It does not
enumerate or hash mutable DATA descendants while Telemt is running. The account
ownership scan inspects external paths without traversing managed runtime roots.
The service is then stopped and disabled; inactive/failed service state, absence
of managed UID processes, listener and Telemt firewall state must be proven.
Only then does `objects-stopped` capture and durably back up the complete current
deployment, including final shutdown writes, before any Nginx/files/account removal.
Nginx source hashes/include set
are rechecked, exact WEB integration removed atomically, tested and reloaded.
Only then are managed files removed with no-follow identity checks, systemd
reloaded, and the account/private group removed. Final absence checks cover the
binary/unit/config/data/manifest/link/account, private 18080 (also 7444 for
SNI), WEB integration and Telemt-owned firewall names. The manager, launchers
and backups remain.

In direct mode both final verification and optional certificate cleanup check
that the HTTPS file is absent from both standard locations and the active
configuration no longer contains the TWPM route. The mode must still match.
A TLS site added later may become the implicit default after removal. Fresh
Install still refuses to replace that default on a subsequent install. The
administrator can explicitly designate the existing default before retrying.
The renewal and sharing checks still apply to certificate cleanup.

DATA is the validated `/var/lib/telemt` mutable boundary. Unknown ordinary files
and directories anywhere beneath it are accepted without name/count allowlists;
manager-generated static anchors remain strict. The stopped walk rejects links,
hardlinks, sockets, FIFOs, devices, mount crossings, unsafe ownership/modes and
extended attributes. Every copied regular file is opened without following links,
fd-identity checked and hashed. The complete stopped snapshot is rechecked before
removal. Runtime outside DATA or future special object types need explicit review.

Before deployment-file removal, rollback leaves runtime bytes untouched and
restores prior service state. After removal starts, rollback restores the exact
authoritative stopped tree: membership, bytes, modes and UID/GID, including files
created/replaced/deleted before stop. Catchable INT/TERM/HUP and failures before
commit restore files as applicable, Nginx, account
identity and prior enabled state, and restart Telemt if it had been active.
Rollback never claims to make a previously broken service healthy. If an identity
was reused/changed or restoration fails, preserve the backup and perform manual
recovery; the manager reports CRITICAL. SIGKILL, power loss, disk failure and
concurrent manual root mutation remain manual-recovery boundaries. There is no
persistent “rollback last action” interface.

Certificate preservation is default. Schema-1
`/var/lib/telemt-web-manager/certificate.json` (root-owned 0600 in a 0700 directory)
contains domain, exact cert name, renewal kind and managed ACME webroot only—no
private key. New installs persist it after certificate validation; uninstall of
v0.1.1 can create it only from the proven manifest and current certificate
contracts. Keeping a webroot lineage also keeps the exact ACME marker/webroot,
ACME HTTP vhost and deploy hook. Standalone renewal retains its free-port-80
contract. Certbot timers/accounts are not removed.

Install → uninstall keeping the certificate → fresh Install of the same domain
revalidates the independent record, paths/key/hostname and supported renewal
state, then reuses the lineage. Missing, malformed or mismatched ownership is not
adopted just because the hostname matches. Fresh rollback retains validated
certificate-only state, while still removing its deployment and owned account.
Preservation avoids unnecessary ACME issuance and rate-limit consumption.

Explicit certificate deletion is a separate phase after core uninstall commits.
It validates all explicit Certbot lineage paths and the installed `delete`
interface, then uses `certbot delete --non-interactive --cert-name DOMAIN`.
No recursive Certbot directory removal is used. Only after confirmed lineage
absence can unused exact manager ACME assets and certificate ownership state be
removed. In-use/changed challenge state is refused. The exact canonical deploy
hook is removed only with the last supported manager-owned lineage.
Before calling Certbot, TWPM compares paths and symlink targets in the active
Nginx configuration and other renewal files. A reference into the certificate's
`live` or `archive` directory, reuse of the webroot outside the verified ACME
site, a shared hook or an indeterminate certificate path stops only cleanup.
The certificate, key and renewal remain available. A separate lineage such
as `proxy.example.com.net` does not share `proxy.example.com` by name.
Review any other services yourself before requesting deletion. Nginx is tested
before/after removal; a failed activation restores the previous ACME vhost.
Failure reports “Telemt uninstall succeeded. Certificate cleanup failed or
requires manual review” and retains backup evidence; Telemt is not resurrected.


## Смена домена после удаления с сохранением сертификата

Этот путь предназначен только для состояния после успешного Uninstall с сохранением
сертификата. Безопасная альтернатива: установить на тот же домен, ничего не удаляя.
Закройте меню менеджера, сохраните снимок VPS и проверьте, что старый сертификат
не используется другими службами. При несовпадении записи или отказе проверки
остановитесь для ручной проверки, не удаляйте файлы для обхода отказа.

**До выполнения команд:** необратимо удаляются deploy-hook
`/etc/letsencrypt/renewal-hooks/deploy/telemt-web-manager`, запись
`/var/lib/telemt-web-manager/certificate.json` и затем пустой каталог
`/var/lib/telemt-web-manager`. Для webroot также удаляются
`/var/lib/telemt-web-manager-acme` с маркером и пустым каталогом challenges,
`/etc/nginx/conf.d/telemt-web-manager-acme.conf` (или `/etc/nginx/sites-enabled/zz-telemt-web-manager-acme.conf`) и старая линия сертификата вместе с закрытым ключом:
`/etc/letsencrypt/live/OLD_DOMAIN`, `/etc/letsencrypt/archive/OLD_DOMAIN`,
`/etc/letsencrypt/renewal/OLD_DOMAIN.conf`. OLD_DOMAIN означает прежний домен.
Для standalone эти три объекта сертификата сохраняются и могут продлеваться
Certbot. Backups, учётные записи Certbot и чужие сертификаты сохраняются.
Для нового домена потребуется новый сертификат с учётом
[лимитов Let's Encrypt](https://letsencrypt.org/docs/rate-limits/).

Все команды блока выполнять **на сервере от root**, в отдельном Bash-подоболочном
процессе, как показано. Проверки используют сохранённую запись, точный hook и
существующий план очистки менеджера. `certificate-cleanup-plan` ничего не удаляет.
При общей ссылке на сертификат, ключ, webroot или hook проверьте настройки
соседнего сайта и продления. До устранения зависимости сохраните прежнюю
линию и не продолжайте очистку. Для webroot только
[Certbot delete](https://eff-certbot.readthedocs.io/en/stable/using.html#deleting-certificates)
удаляет старую линию; вручную удалять live/archive/renewal нельзя.

```bash
(
    set -e
    source /opt/telemt-web-manager/telemt-web-manager.sh
    TMP=$(mktemp -d /tmp/telemt-web-manager.XXXXXXXX)
    trap cleanup EXIT
    take_lock
    DOMAIN=$(jq -er .domain "$STATE/certificate.json")
    helper certificate-only-state "$STATE"
    helper certificate-record-check "$STATE" "$DOMAIN" "$CERT_ROOT" "$ACME_ROOT" "$NGINX_ROOT"
    validate_certificate identity
    renewal_deploy_hook_contract
    nginx_test
    helper certificate-cleanup-plan "$TMP/certificate-cleanup.json" "$STATE" "$DOMAIN" "$CERT_ROOT" "$ACME_ROOT" "$NGINX_ROOT" "$RENEW_HOOK"
    if [[ $(jq -er .renewal_kind "$STATE/certificate.json") == webroot ]]; then
        certbot delete --non-interactive --cert-name "$DOMAIN"
    fi
    helper certificate-cleanup-remove "$TMP/certificate-cleanup.json"
    nginx_test
    nginx_reload
)
```

Ожидается exit 0: запись, пустой state и hook отсутствуют; для webroot отсутствуют
также перечисленные ACME-объекты и старая линия; Nginx прошёл проверку и перечитан.
Не продолжайте после ненулевого кода. Затем на сервере от root запустите
`bash /opt/telemt-web-manager/telemt-web-manager.sh`, выберите Install и укажите
новый свободный домен с правильным DNS. Ожидается новая установка с отдельным
сертификатом. Удаление одного certificate.json недостаточно: пустой state
вызывает отказ, а после удаления пустого state остаётся отказ по hook.

## Оригинальные сайты v0.3: текущий контракт

Fresh Install генерирует через штатный `secrets` один из трёх утверждённых сайтов.
После проверки исходных ресурсов и результата публикуются ровно 11 готовых файлов
в `/var/www/telemt-web-manager`: root:root, каталог 0755, файлы 0644. Генератор,
шаблоны, метаданные выбора и демонстрационные материалы публично не устанавливаются.
Исходники встроены в доверенный `lib/safety.py`; bootstrap по-прежнему устанавливает
согласованную пару Bash/Python, без независимой загрузки ресурсов.

Сайт создаётся только при новой установке. Install для существующей установки,
Check, Repair, Universal Update и bootstrap не меняют его. Пункта смены сайта больше
нет: меню содержит Install, Update, Check, Repair, Show link, Uninstall и выход 0.
Новый сайт возможен только после штатного удаления и новой установки.

Новая конфигурация Telemt использует исключительно:

```toml
[web.vhosts.decoy]
mode = "http_upstream"
upstream = "http://127.0.0.1:18081"
```

Для новой установки это первоначальный порт. Если он уже занят (например,
Xray), менеджер выбирает первый свободный loopback-порт из диапазона
`18081-18090`. Учитываются и открытые сокеты, и порты в активных файлах
Nginx, даже когда служба остановлена. Выбранный порт фиксируется в TOML и точной конфигурации Nginx.
Check, Repair, Universal Update и Uninstall не выбирают порт заново.
Существующие установки на `18081` сохраняют прежний контракт.
Чужие службы не останавливаются; отсутствие свободного порта вызывает
безопасный отказ до изменения конфигурации.

TOML, WEB/carrier, секреты, сертификаты и DATA сохраняют остальные контракты.
Telemt заменяет Host адресом origin; локальный сервер не требует публичного Host.
`DATA/public` новой установки остаётся пустым. Исторические `static_directory`
установки с прежними HTML/CSS обслуживаются без миграции и ротации.

Весь HTTP-контракт остаётся в одном принадлежащем TWPM файле
`/etc/nginx/conf.d/telemt-web-manager.conf`. Сохранены TLS server :7444,
`upstream twpm_web_backend` (:18080, `keepalive 32`), HTTP/1.1, заголовки,
тайм-ауты и stream-маршруты. Добавлен только локальный HTTP server:

```nginx
server {
    listen 127.0.0.1:18081;
    server_name _;
    root /var/www/telemt-web-manager;
    index index.html;
    absolute_redirect off;
    server_tokens off;
    autoindex off;
    charset utf-8;
    access_log off;
    error_log /dev/null crit;
    default_type application/octet-stream;
    types {
        text/html html;
        text/css css;
        image/svg+xml svg;
        image/x-icon ico;
        text/plain txt;
    }
    add_header Content-Security-Policy "default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'" always;
    error_page 404 /404.html;
    location / { try_files $uri $uri/ =404; }
}
```

Перед upstream в том же vhost записывается комментарий
`# TWPM original site v0.3 sha256: <digest>`. Digest — SHA256 UTF-8 JSON-массива
отсортированных пар `[имя файла, SHA256 содержимого]`, разделители `,` и `:`.
Существующий `nginx_sha256` в manifest закрепляет точный vhost и этот digest;
новых полей manifest и форматов Update state нет. Владение проверяется по точному
шаблону, сохранённому SHA256, именам 11 файлов, их содержимому, владельцу, правам,
безопасным предкам и отсутствию ссылок. Чужие/изменённые файлы блокируют операции;
Uninstall не удаляет их автоматически. Новая установка отказывается при отсутствии
свободного origin-порта из диапазона 18081-18090, существующем document root
или конфликтующей Nginx-конфигурации.
Существующий механизм Fresh backup/rollback охватывает новый каталог.

Принимаются ровно три известных HTTP-шаблона: исторический прямой backend,
исторический keepalive и новый keepalive + HTTP-origin. Оба stream-формата
(legacy inline и extension includes) сохраняются без переноса. Старый сайт не
резервирует новый каталог или порт. Оптимизация старого прямого backend может
включить keepalive по существующему явному подтверждению, но не меняет сайт.

Universal Update проверяет новую установку с неизменным TOML: копирует проверенный
сайт и установленный доверенный Nginx в существующий private root. В существующем
сетевом namespace/chroot временный Nginx работает с отдельным числовым UID, без
capabilities; его временные файлы ограничены private root. Оба процесса не получают
доступ к рабочему Nginx или чужим сайтам; origin-процесс не может читать приватный
TOML кандидата.
Проверки сайта входят в обычную транзакцию Update с сохранением DATA, LKG и recovery.

**3X-UI Backup:** актуальный 3X-UI AUTO NGINX распознаёт штатные конфигурации TWPM
(подтверждено владельцем на живом сервере 2026-11-11). Backup 3x не заменяет
резервное копирование данных самого Telemt.

Обычные HTTP/HTTPS и авторизованные WEB-тесты не доказывают устойчивость к DPI,
активному зондированию или блокировкам провайдера.

## Update presentation и историческая приёмка 1.0.0

TTY Update shows release selection, preparation, service stop and DATA
verification, activation and controlled restart. It reports installed and
selected versions, failure stage and recovery outcome without a countdown.
NO_COLOR disables ANSI colors. TERM=dumb and non-TTY output remain line-oriented.
Interactive Russian uses localized messages. Noninteractive diagnostics remain English.

Owner live acceptance of these 1.0.0 paths completed on Ubuntu 26.04 x86_64 after
`xPROMSx/3x-ui-auto-nginx` Fresh Install, using exact manager commit
`1b23cf92b1a1a6b69b7d47b3e47ac3bd28dfcc9d`. Telemt Fresh Install 3.5.12 reused the
existing Let's Encrypt certificate; SOCKS5 upstream and real Telegram WEB passed.
The initial inline-CSS CSP failure was fixed with local `/cover.css`, preserving
strict CSP. Fake Sites, Service Status, random cover changes and TTY progress passed.

Normal Update 3.5.12 → 3.5.14 passed 150s stability + 45s restart acceptance.
TOML, index.html, cover.css and WEB-link bytes remained identical through Update.
The journal was COMMITTED (`kind=update`, `error=null`, `restored=false`,
`normalized=true`), with identical receipt/manager/DATA generation IDs. Official
3.5.14 commit: `9d5b896bb695c55e2905b82f276da84e45a0a2ec`; installed binary SHA256:
`feb1d8779de0b86c6c43d1b871020ec94b11fad9fec5612b07b278edfd2181ff`.
A subsequent random cover change changed index.html while cover.css remained
6772 bytes, SHA256 `8bf41f327d642d6f5b63e2efa368335c18729e58a389357ff56175c0f860c4d4`.
Final Check: OK, errors=0, warnings=0. Real Telegram passed after both Update and
cover change. This records owner-provided live evidence, not a new Codex VPS test.
