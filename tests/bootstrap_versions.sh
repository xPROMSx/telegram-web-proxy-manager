#!/usr/bin/env bash
# Read-only SemVer/source/parser tests; full transactions remain in bootstrap.sh.
set -Eeuo pipefail
cd -- "$(dirname -- "$0")/.."
# shellcheck source=install.sh
source ./install.sh
SANDBOX=$(mktemp -d)
trap 'rm -rf -- "$SANDBOX"' EXIT
if [[ ${1:-} == --release-tag ]]; then
    (( $# == 2 )) || bootstrap_die 'Usage: tests/bootstrap_versions.sh --release-tag vX.Y.Z'
    if [[ ! $2 =~ ^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$ ]]; then
        bootstrap_die 'Expected a stable release tag vMAJOR.MINOR.PATCH'
    fi
    commit=$(git rev-parse --verify "refs/tags/$2^{commit}") || bootstrap_die "Release tag $2 does not exist"
    python3 tools/prepare_release.py "$2" "$commit" --output "$SANDBOX/assets"
    (
        cd -- "$SANDBOX/assets"
        sha256sum --check --strict SHA256SUMS
    )
    printf 'ok - release %s built and verified from tag commit %s\n' "$2" "$commit"
    exit 0
fi
{ bootstrap_version_code; cat <<'PY'
import sys
root = Path(sys.argv[1])
ordered = ['1.2.3-alpha', '1.2.3-alpha.1', '1.2.3-alpha.2', '1.2.3-alpha.10',
           '1.2.3-alpha.beta', '1.2.3-beta', '1.2.3-beta.1', '1.2.3-rc.99', '1.2.3']
assert all(version_key(a) < version_key(b) for a, b in zip(ordered, ordered[1:]))
assert version_key('1.2.3') > version_key('1.2.2')
assert version_key('1.10.0') > version_key('1.9.99')
assert version_key('1.2.3-1') < version_key('1.2.3-alpha')
assert version_key('1.2.3-alpha') < version_key('1.2.3-alpha.0')
assert version_key('1.2.3+linux.1') == version_key('1.2.3+sha.123') == version_key('1.2.3')
assert version_key('1.2.3-rc.1+build') == version_key('1.2.3-rc.1+sha.123')
assert version_key('1.2.3-0a') > version_key('1.2.3-99999999999999999999')
huge = '9' * 5000
assert version_key(huge+'.0.0') > version_key('9.0.0')
assert version_key('1.2.3-'+huge) > version_key('1.2.3-999')
for bad in ('01.2.3', '1.02.3', '1.2.03', '1.2', '1.2.3.4', '1.2.3-',
            '1.2.3-alpha..1', '1.2.3-01', '1.2.3-a.00', '1.2.3+', '1.2.3+a..b',
            '1.2.3-a_b', '1.2.3+/', '1.2.3\n', '１.2.3', '', 'v1.2.3'):
    try: version_key(bad)
    except ValueError: pass
    else: raise AssertionError(bad)
print('ok - SemVer numeric core; alpha.10 > alpha.2; stable > rc.99; numeric < text; shorter equal prefix; build metadata ignored; huge numbers; invalid forms')
script = root / 'installed.sh'
marker = root / 'executed'
prefix = '\n'.join(Path('telemt-web-manager.sh').read_text().split('\n')[:6]) + '\n'
script.write_text(prefix+'readonly SCRIPT_VERSION=0.1.1\ntouch '+str(marker)+'\n')
assert manager_version(script) == '0.1.1' and not marker.exists()
# Real manager declarations and variable references remain supported.
assert manager_version('telemt-web-manager.sh') == '1.3.6'
for bad in ('', '# readonly SCRIPT_VERSION=0.1.1', 'readonly SCRIPT_VERSION=01.1.1',
            'readonly SCRIPT_VERSION="0.1.1"', ' readonly SCRIPT_VERSION=0.1.1',
            'readonly SCRIPT_VERSION=0.1.1 # comment', 'SCRIPT_VERSION=0.1.1',
            'readonly SCRIPT_VERSION=0.1.1\nreadonly SCRIPT_VERSION=0.1.1',
            'readonly SCRIPT_VERSION=0.1.1\nSCRIPT_VERSION=0.2.0',
            'text="readonly SCRIPT_VERSION=0.1.1"',
            "text='\nreadonly SCRIPT_VERSION=0.1.1\n'",
            'cat <<EOF\nreadonly SCRIPT_VERSION=0.1.1\nEOF',
            'readonly SCRIPT_VERSION=$(touch '+str(marker)+')',
            'if true; then readonly SCRIPT_VERSION=0.1.1; fi',
            'readonly SCRIPT_VERSION=0.1.1\nreadonly SCRIPT_VERSION',
            'readonly SCRIPT_VERSION=0.1.1\r\n'):
    script.write_text(prefix+bad)
    try: manager_version(script)
    except ValueError: pass
    else: raise AssertionError(bad)
    assert not marker.exists()
print('ok - installed version parser: missing/malformed/duplicate/ambiguous/nested/quoted/substitution refused; malicious content never executed')
PY
} | python3 - "$SANDBOX"

# Validate the actual downloaded-pair path without root or executing either file.
BOOTSTRAP_TMP=$SANDBOX
cp telemt-web-manager.sh "$SANDBOX/telemt-web-manager.sh"
cp lib/safety.py "$SANDBOX/safety.py"
validate_manager_pair
cp "$SANDBOX/telemt-web-manager.sh" "$SANDBOX/valid-script"
for mode in version header duplicate substitution; do
    cp "$SANDBOX/valid-script" "$SANDBOX/telemt-web-manager.sh"
    case $mode in
        version) sed -i 's/^readonly SCRIPT_VERSION=.*/readonly SCRIPT_VERSION=0.1.0/' "$SANDBOX/telemt-web-manager.sh";;
        header) sed -i '2c# unrelated script' "$SANDBOX/telemt-web-manager.sh";;
        duplicate) printf '\nreadonly SCRIPT_VERSION=0.1.1\n' >>"$SANDBOX/telemt-web-manager.sh";;
        substitution) sed -i "s|^readonly SCRIPT_VERSION=.*|readonly SCRIPT_VERSION=\$(touch '$SANDBOX/marker')|" "$SANDBOX/telemt-web-manager.sh";;
    esac
    if (validate_manager_pair) >"$SANDBOX/validation.log" 2>&1; then bootstrap_die "Downloaded pair unexpectedly accepted: $mode"; fi
    [[ ! -e $SANDBOX/marker ]]
    printf 'ok - downloaded manager %s refused before commit; no shell execution\n' "$mode"
done
cp "$SANDBOX/valid-script" "$SANDBOX/telemt-web-manager.sh"
printf 'print("unrecognized helper")\n' >"$SANDBOX/safety.py"
if (validate_manager_pair) >"$SANDBOX/validation.log" 2>&1; then bootstrap_die 'Unrecognized helper accepted'; fi
printf 'ok - syntactically valid unrelated helper refused before commit\n'
# Exercise the real locked guard on non-root fixtures. Admit the fixture UID/GID
# and stop on any staging attempt. CI separately exercises real root ownership.
(
    INSTALL_DIR=$SANDBOX/opt/manager
    LAUNCHER=$SANDBOX/bin/telemt-web-manager
    CANONICAL_LAUNCHER=$SANDBOX/bin/telegram-web-proxy-manager
    BOOTSTRAP_LOCK=$SANDBOX/lock/manager
    MANAGER_STATE=$SANDBOX/state
    MANAGER_SYSTEMD_ROOT=$SANDBOX/systemd
    BOOTSTRAP_TMP=$SANDBOX/candidate
    mkdir -p "$INSTALL_DIR/lib" "$SANDBOX/bin" "$SANDBOX/lock" \
        "$MANAGER_STATE" "$MANAGER_SYSTEMD_ROOT" "$BOOTSTRAP_TMP" "$SANDBOX/foreign"
    for file in data nginx tls certificates; do printf 'fixture\n' >"$SANDBOX/foreign/$file"; done
    printf 'fixture\n' >"$MANAGER_STATE/manifest"
    for launcher in "$LAUNCHER" "$CANONICAL_LAUNCHER"; do
        printf '#!/bin/sh\nexec %s "$@"\n' "$INSTALL_DIR/telemt-web-manager.sh" >"$launcher"
        chmod 755 "$launcher"
    done
    python3() {
        sed -e '/^    for item in (path, \*path.parents):$/a\        if item not in (dest.parent.parent, *dest.parent.parent.parents) and dest.parent.parent not in item.parents: raise AssertionError("fixture path escaped")' \
            -e '/^    for item in (path, \*path.parents):$/a\        if item in dest.parent.parent.parents: continue' \
            -e 's/if info.st_uid != 0 or stat/if info.st_uid != os.getuid() or stat/' \
            -e 's/info.st_uid != 0 or info.st_nlink/info.st_uid != os.getuid() or info.st_nlink/' \
            -e 's/target.stat().st_gid != 0/target.stat().st_gid != os.getgid()/' \
            -e '/^stage = None$/a tempfile.mkdtemp = lambda **kwargs: sys.exit("fixture reached staging")' \
            | command python3 "$@"
    }
    snapshot() {
        stat -c '%d:%i:%f' "$INSTALL_DIR"
        sha256sum "$INSTALL_DIR/telemt-web-manager.sh" "$INSTALL_DIR/lib/safety.py" \
            "$LAUNCHER" "$CANONICAL_LAUNCHER" "$MANAGER_STATE/manifest" "$SANDBOX"/foreign/*
    }
    failed=0
    for installed in 1.3.6 2.0.0; do
        candidate=2.0.0
        [[ $installed != 2.0.0 ]] || candidate=1.3.6
        for pair in "$INSTALL_DIR" "$BOOTSTRAP_TMP"; do
            version=$candidate helper=$pair/safety.py
            if [[ $pair == "$INSTALL_DIR" ]]; then version=$installed helper=$pair/lib/safety.py; fi
            sed "s/^readonly SCRIPT_VERSION=.*/readonly SCRIPT_VERSION=$version/" \
                "$SANDBOX/valid-script" >"$pair/telemt-web-manager.sh"
            sed "s/^UPDATE_MANAGER_VERSION = .*/UPDATE_MANAGER_VERSION = '$version'/" lib/safety.py >"$helper"
        done
        before=$(snapshot)
        for VERSION in '' "v$candidate"; do
            if commit_manager_pair >"$SANDBOX/major.log" 2>&1; then
                bootstrap_die "Cross-major update succeeded: $installed to $candidate"
            fi
            if ! grep -Fq "Installed manager $installed; selected $candidate; cross-major update refused" "$SANDBOX/major.log"; then
                cat "$SANDBOX/major.log" >&2
                printf 'Missing cross-major refusal: %s to %s (%s)\n' "$installed" "$candidate" "${VERSION:-latest}" >&2
                failed=1
                continue
            fi
            [[ $(snapshot) == "$before" ]]
            printf 'ok - cross-major %s to %s (%s) refused before staging; fixtures unchanged\n' \
                "$installed" "$candidate" "${VERSION:-latest}"
        done
    done
    (( failed == 0 ))
)

(
    # Protocol policy is enforced before curl contacts an HTTP endpoint.
    # shellcheck disable=SC2218
    if bootstrap_download 'http://127.0.0.1:1/release' "$SANDBOX/http" >"$SANDBOX/http.log" 2>&1; then
        bootstrap_die 'HTTP download accepted'
    fi
    grep -Fq 'Protocol "http" disabled' "$SANDBOX/http.log"
    curl() {
        # Simulate the HTTPS transport reporting an HTTP redirect, while requiring
        # the very option that prevents curl from following it.
        [[ $* == *"--proto-redir =https"* ]] || bootstrap_die 'Missing HTTPS-only redirect policy'
        return 1
    }
    # shellcheck disable=SC2218
    # shellcheck disable=SC2218
    if bootstrap_download 'https://example.invalid/release' "$SANDBOX/redirect"; then
        bootstrap_die 'Unsafe redirect accepted'
    fi
    printf 'ok - curl disables HTTP and requires HTTPS-only redirects\n'
)

# Resolve only the explicitly selected published release in these fixtures.
fixture_mode=''
bootstrap_download() {
    local url=$1 target=$2
    case $url in
        *'/releases/tags/'*)
            python3 - "$target" "$fixture_mode" "${url##*/}" <<'PYRELEASE'
import json, sys
path, mode, tag = sys.argv[1:]
value = dict(id=1, url='https://api.github.com/repos/xPROMSx/telemt-web-manager/releases/1',
             tag_name=tag, draft=False, prerelease=False, assets=[],
             published_at='2026-01-01T00:00:00Z',
             html_url='https://github.com/xPROMSx/telemt-web-manager/releases/tag/'+tag)
if mode == 'draft': value['draft'] = True
if mode == 'foreign': value['html_url'] = 'https://github.com/attacker/foreign/releases/tag/'+tag
if mode == 'flags': value['prerelease'] = 0
if mode == 'unpublished': value['published_at'] = None
if mode == 'wrong-tag': value['tag_name'] = 'v9.9.9'
if mode == 'malformed': value = []
text = json.dumps(value)
if mode == 'duplicate': text = text.replace('"draft": false', '"draft": true, "draft": false')
__import__('pathlib').Path(path).write_text(text)
PYRELEASE
            ;;
        *'/git/ref/tags/'*)
            if [[ $fixture_mode == annotated || $fixture_mode == annotated-mismatch ]]; then
                printf '{"ref":"refs/tags/%s","object":{"type":"tag","sha":"%040d"}}' "${url##*/}" 2 >"$target"
            elif [[ $fixture_mode == bad-ref ]]; then
                printf '{"ref":"refs/tags/wrong","object":{"type":"commit","sha":"oops"}}' >"$target"
            else printf '{"ref":"refs/tags/%s","object":{"type":"commit","sha":"%040d"}}' "${url##*/}" 1 >"$target"; fi;;
        *'/git/tags/'*)
            if [[ $fixture_mode == annotated-mismatch ]]; then
                printf '{"sha":"%040d","object":{"type":"commit","sha":"%040d"}}' 3 1 >"$target"
            else printf '{"sha":"%040d","object":{"type":"commit","sha":"%040d"}}' 2 1 >"$target"; fi;;
        *) return 1;;
    esac
}
select_release() {
    local fixture_mode=$1 expected=$2 explicit=${3:-v1.1.2}
    if (BOOTSTRAP_TMP=$SANDBOX VERSION=$explicit; resolve_manager_release; [[ $MANAGER_TAG == "$expected" ]]) >"$SANDBOX/result" 2>&1; then
        [[ -n $expected ]] || bootstrap_die "Unexpected release acceptance: $fixture_mode"
    else
        [[ -z $expected ]] || { cat "$SANDBOX/result" >&2; bootstrap_die "Release selection failed: $fixture_mode"; }
    fi
    printf 'ok - explicit release %s (%s)\n' "$fixture_mode" "${expected:-refused}"
}
select_release valid v1.1.2
select_release annotated v1.1.2
select_release valid v1.2.3-alpha.10 v1.2.3-alpha.10
select_release valid v1.2.3+sha.123 v1.2.3+sha.123
for fixture_mode in draft foreign flags unpublished wrong-tag malformed duplicate bad-ref annotated-mismatch; do
    select_release "$fixture_mode" ''
done
for explicit in 'v1.2.3-01' '../../other' 'v1.2.3-rc.1+build'; do
    select_release valid '' "$explicit"
done
