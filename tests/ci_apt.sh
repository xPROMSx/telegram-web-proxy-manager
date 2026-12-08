#!/usr/bin/env bash
# CI only. Bound network phases before dpkg can change the installed system.
set -euo pipefail

if [[ ${1:-} == --image ]]; then
    shift
    sources=$(mktemp -d)
    trap 'rm -rf -- "$sources"' EXIT
    chmod 0755 "$sources"
    cp -r /etc/apt/sources.list.d/. "$sources/"
    sed -i 's|^URIs: http://|URIs: https://|' "$sources/ubuntu.sources"
    export DEBIAN_FRONTEND=noninteractive
    set -- apt-get -o "Dir::Etc::sourceparts=$sources" \
        -o Acquire::https::CaInfo=/run/secrets/system-ca.pem -- --no-install-recommends "$@"
fi

apt=()
while [[ $1 != -- ]]; do
    apt+=("$1")
    shift
done
shift
network=(-o Acquire::Retries=1 -o Acquire::http::Timeout=15 -o Acquire::https::Timeout=15)

TIMEFORMAT='APT index update: %R s'
time timeout -k 5s 3m "${apt[@]}" "${network[@]}" -o APT::Update::Error-Mode=any update
TIMEFORMAT='APT package download: %R s'
time timeout -k 5s 5m "${apt[@]}" "${network[@]}" --download-only install -y "$@"
TIMEFORMAT='APT local install: %R s'
time "${apt[@]}" --no-download install -y "$@"
