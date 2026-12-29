#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "$0")/.."
python3 -m unittest discover -s tests -p 'test_*.py' -v
ROOT=$PWD
SANDBOX=$(mktemp -d)
trap 'rm -rf -- "$SANDBOX"' EXIT
export ROOT SANDBOX

run_case() {
    local name=$1
    shift
    if (set -Eeuo pipefail; "$@"); then
        printf 'ok - %s\n' "$name"
    else
        printf 'FAIL - %s\n' "$name" >&2
        exit 1
    fi
}

# Every case executes a new shell: no conditional-function errexit masking.
# SC2016: this literal is executed by the child Bash, which must expand its variables.
# shellcheck disable=SC2016
run_case 'direct and SOCKS config; generated secret never logged' bash -c '
source "$ROOT/telemt-web-manager.sh"
DOMAIN=proxy.example.com PUBLIC_IP=203.0.113.10
token=$(openssl rand -hex 16)
generate_config "$token" >"$SANDBOX/direct.toml"
helper config-info "$SANDBOX/direct.toml" >"$SANDBOX/info"
grep -qx direct "$SANDBOX/info"
! grep -Fq "$token" "$SANDBOX/info"
SOCKS=127.0.0.1:1080
generate_config "$token" >"$SANDBOX/socks.toml"
helper config-info "$SANDBOX/socks.toml" >"$SANDBOX/info"
grep -qx 127.0.0.1:1080 "$SANDBOX/info"
! grep -Fq "$token" "$SANDBOX/info"
'

# SC2016: this literal is executed by the child Bash, which must expand its variables.
# shellcheck disable=SC2016
run_case 'SOCKS Telegram success and failure; direct skips probe' bash -c '
source "$ROOT/telemt-web-manager.sh"
curl() { [[ $* == *https://api.telegram.org/* && $* == *socks5h://127.0.0.1:1080* ]]; }
SOCKS=127.0.0.1:1080
socks_probe
curl() { return 1; }
! socks_probe
SOCKS=
socks_probe
'

# BIN-only update cases now live in the stronger root filesystem/journal crash
# matrix (tests/update_transactions.py): equal health, rejected candidate,
# concurrent config edit, full DATA/binary rollback and future release policy.
# The engine probes the current route before release discovery. Calling it
# from the outer shell as well repeats public HTTPS and optional SOCKS traffic.
# shellcheck disable=SC2016
run_case 'Update checks existing routes once through the transactional helper' bash -c '
source "$ROOT/telemt-web-manager.sh"
load_installation() { [[ $1 == update ]]; DOMAIN=proxy.example.com; }
path_health() { exit 57; }
nginx_test() { printf "nginx "; }
nginx_port_owned() { [[ $1 == 18081 ]] && printf "origin "; }
http_ok() { printf "%s " "${!#%%:*}"; }
socks_probe() { printf socks; }
universal_update() { [[ $DOMAIN == proxy.example.com ]] && route_health 18081; }
download_candidate() { exit 58; }
update_manager >"$SANDBOX/update-route"
[[ $(cat "$SANDBOX/update-route") == "nginx origin http http https https socks" ]]
preflight() { :; }; take_lock() { :; }; recover_update() { :; }
universal_update() { printf "Rollback complete\n" >&2; return 23; }
set +e
(set -e; main --update) >"$SANDBOX/update-failure" 2>&1
status=$?
set -e
[[ $status == 23 && $(cat "$SANDBOX/update-failure") == "Rollback complete" ]]
'

# SC2016: this literal is executed by the child Bash, which must expand its variables.
# shellcheck disable=SC2016
run_case 'readiness handles 18-second cold start and bounded timeout' bash -c '
source "$ROOT/telemt-web-manager.sh"
tick=0
now() { printf "%s\n" "$tick"; }
pause() { tick=$((tick+1)); }
systemctl() { printf active; }
service_active() { return 0; }
listener_ready() { (( tick >= 18 )); }
wait_ready 90
[[ $tick == 18 ]]
tick=0
listener_ready() { return 1; }
! wait_ready 3
[[ $tick == 3 ]]
systemctl() { printf failed; }
! wait_ready 90
'

# SC2016: this literal is executed by the child Bash, which must expand its variables.
# shellcheck disable=SC2016
run_case 'nginx validation failure restores all mutations' bash -c '
source "$ROOT/telemt-web-manager.sh"
NGINX_ROOT="$SANDBOX/nginx"
cp -r "$ROOT/tests/fixtures/nginx" "$NGINX_ROOT"; mkdir "$NGINX_ROOT/conf.d"
TMP="$SANDBOX/nginx-tmp"; mkdir "$TMP"
DOMAIN=proxy.example.com BACKUP_ROOT="$SANDBOX/nginx-backups"
nginx_plan
before=$(sha256sum "$NGINX_ROOT/stream.conf")
nginx_test() { [[ ! -e $NGINX_ROOT/conf.d/telemt-web-manager.conf ]]; }
nginx_reload() { return 0; }
systemctl() { return 0; }
set +e
(trap cleanup EXIT; backup_begin; ARMED=1 INSTALLING=1; apply_nginx) >"$SANDBOX/nginx.log" 2>&1
rc=$?
set -e
[[ $rc != 0 && $(sha256sum "$NGINX_ROOT/stream.conf") == "$before" ]]
[[ ! -e $NGINX_ROOT/conf.d/telemt-web-manager.conf ]]
'

# SC2016: this literal is executed by the child Bash, which must expand its variables.
# shellcheck disable=SC2016
run_case 'DNS mismatch refuses before mutation' bash -c '
source "$ROOT/telemt-web-manager.sh"
TMP="$SANDBOX/dns"; mkdir "$TMP"
DOMAIN=proxy.example.com PUBLIC_IP=203.0.113.10
dig() { if [[ $* == *" A "* ]]; then printf 203.0.113.11; fi; }
set +e
(dns_preflight; touch "$SANDBOX/destructive") >"$SANDBOX/dns.log" 2>&1
rc=$?
set -e
[[ $rc != 0 && ! -e $SANDBOX/destructive ]]
'

# SC2016: this literal is executed by the child Bash, which must expand its variables.
# shellcheck disable=SC2016
run_case 'concurrent mutation is refused' bash -c '
source "$ROOT/telemt-web-manager.sh"
LOCK="$SANDBOX/lock"
take_lock
set +e
bash -c '\''source "$ROOT/telemt-web-manager.sh"; LOCK="$SANDBOX/lock"; take_lock'\'' >"$SANDBOX/lock.log" 2>&1
rc=$?
set -e
[[ $rc != 0 ]]
'

# SC2016: this literal is executed by the child Bash, which must expand its variables.
# shellcheck disable=SC2016
run_case 'non-interactive menu fails promptly' bash -c '
if timeout 5 bash "$ROOT/telemt-web-manager.sh" </dev/null >"$SANDBOX/menu.log" 2>&1; then exit 1; fi
grep -q "No interactive terminal" "$SANDBOX/menu.log"
'

mkdir -p "$SANDBOX/direct-nginx/conf.d"
printf '%s\n' 'events {} http { include conf.d/*.conf; server { listen 80 default_server; } }' >"$SANDBOX/direct-nginx/nginx.conf"
run_case 'direct HTTPS rollback' bash tests/nginx-rollback.sh "$SANDBOX/direct-nginx"
