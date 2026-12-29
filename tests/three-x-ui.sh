#!/usr/bin/env bash
# Test the complete emitted config of the pinned Fresh Install script.
set -Eeuo pipefail
cd -- "$(dirname -- "$0")/.."
fixture_dir=$(mktemp -d)
trap 'rm -rf -- "$fixture_dir"' EXIT
script=x-ui-latest.sh
first=(legacy webroot v2.1.7 v2.1.7-ipv4)
second=(v2.1.7-no-vision v2.1.7-ipv4-no-vision includes includes-ipv4 v1.6.2)
if [[ ${1:-} == --part ]]; then
    case ${2:-} in
        1) profiles=("${first[@]}");;
        2) profiles=("${second[@]}");;
        *) echo 'Usage: three-x-ui.sh [--part 1|2] [source-directory]' >&2; exit 2;;
    esac
    shift 2
else
    profiles=("${first[@]}" "${second[@]}")
fi
[[ $# -le 1 ]]
for profile in "${profiles[@]}"; do
    root="$fixture_dir/$profile"
    source_args=()
    if [[ $# == 1 ]]; then source_args=(--source "$1/$profile"); fi
    python3 tests/three_x_ui.py "$root" --script "$script" --profile "$profile" "${source_args[@]}"
    # The reported v1.6.2 SNI topology needs only the real Nginx check.
    if [[ $profile == v1.6.2 ]]; then bash tests/nginx.sh "$root"; continue; fi
    bash tests/fresh.sh "$root"
    bash tests/nginx-rollback.sh "$root"
    bash tests/acme.sh "$root"
    bash tests/nginx.sh "$root"
    printf 'ok - full %s %s topology: install/idempotence/ACME/rollback/real Nginx\n' "$profile" "$script"
done
