#!/usr/bin/env bash
# REAL boot + hard power-loss recovery. No privileged Docker/host mounts/network.
set -Eeuo pipefail
cd -- "$(dirname -- "$0")/.."
# shellcheck source=tests/update_boot_diagnostics.sh
source tests/update_boot_diagnostics.sh
family=${1:?Guest family required}
case $family in
    24.04|26.04) base=ubuntu:$family kernel=linux-image-generic ;;
    debian13) base=debian:13 kernel=linux-image-amd64 ;;
    *) exit 1 ;;
esac
work=${TELEMT_UPDATE_BOOT_DIR:?Private outside-checkout boot evidence required}
artifacts=${TELEMT_UPDATE_ARTIFACTS:?Verified official artifacts required}
exec 3>&2
printf 'Boot prep start: workspace (mkdir and mktemp for %s)\n' "$family" >&3
if boot_logs=$( { mkdir -p "$work" && mktemp -d "$work/prepare-$family.XXXXXXXX"; } 2>/dev/null); then
    :
else
    status=$?
    printf 'Boot prep failed: workspace (exit %s; private log unavailable)\n' "$status" >&3
    exit "$status"
fi

build_image() (
    local ca=${SSL_CERT_FILE:-/etc/ssl/certs/ca-certificates.crt}
    local -a secrets=(--secret "id=system_ca,src=$ca")
    trap 'rm -f -- "$boot_logs/apt-mirrors.txt"' EXIT
    if [[ -f $boot_logs/apt-mirrors.txt ]]; then
        secrets+=(--secret "id=ubuntu_mirrors,src=$boot_logs/apt-mirrors.txt")
    fi
    docker build "${secrets[@]}" --build-arg "BASE_IMAGE=$base" --build-arg "KERNEL=$kernel" \
        -f tests/update_boot.Dockerfile --iidfile "$boot_logs/image-id" .
)

create_container() { docker create "$image" >"$boot_logs/container-id"; }
export_container() { docker export "$container" >"$work/rootfs-$family.tar"; }
prepare_container() {
    local status=0
    docker run --rm --network=none -v "$work:/work" -v "$PWD:/src:ro" "$image" \
        bash /src/tests/update_boot_prepare.sh "$family" "${boot_logs##*/}" || status=$?
    # The guest writes only fixed messages to this file. Docker output stays private.
    cat -- "$boot_logs/guest-status" >&3 || :
    return "$status"
}

boot_stage docker-available 'command -v docker' command -v docker
if [[ $base == ubuntu:* ]]; then
    boot_stage apt-mirrorlist 'read configured runner APT mirrorlist' \
        bash tests/ci_apt.sh --runner-mirrorlist "$boot_logs/apt-mirrors.txt"
fi
if [[ $family == 24.04 ]]; then
    # Only this guest exercises the published manager -> candidate transition.
    for file in telemt-web-manager.sh safety.py; do
        boot_stage "previous-$file" "download v2.0.0 $file" curl --proto '=https' --proto-redir '=https' \
            -fsSL --max-time 60 --max-filesize 8388608 -o "$boot_logs/$file" \
            "https://github.com/xPROMSx/telegram-web-proxy-manager/releases/download/v2.0.0/$file"
    done
fi
boot_stage docker-build 'docker build' build_image
image=$(<"$boot_logs/image-id")
boot_stage docker-create 'docker create' create_container
container=$(<"$boot_logs/container-id")
trap 'docker rm -f "$container" >/dev/null 2>&1' EXIT
boot_stage docker-export 'docker export' export_container
boot_stage docker-remove 'docker rm' docker rm "$container"
trap - EXIT
: >"$boot_logs/guest-status"
boot_stage docker-prepare 'docker run update_boot_prepare.sh' prepare_container
printf 'Boot test start: python3 tests/update_boot_host.py (KVM and guest boot)\n' >&3
python3 tests/update_boot_host.py "$family" "$work" "$PWD" "$artifacts" "$image"
# Private guest disks contain fixture keys and are large. Preserve bounded boot
# logs, but reclaim only these exact generated files after all assertions pass.
rm -- "$work/rootfs-$family.tar" "$work/boot-$family/disk.img"
