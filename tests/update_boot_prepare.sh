#!/usr/bin/env bash
# Runs ONLY inside the disposable Docker image; materializes an actual ext4 VM.
set -Eeuo pipefail
family=$1
flavor=generic
if [[ $family == debian13 ]]; then flavor=amd64; fi
boot_logs=/work/$2
# shellcheck source=tests/update_boot_diagnostics.sh
source /src/tests/update_boot_diagnostics.sh
exec 3>>"$boot_logs/guest-status"

configure_initramfs() {
    printf 'virtio_pci\nvirtio_blk\next4\n9p\n9pnet\n9pnet_virtio\n' >>etc/initramfs-tools/modules
}

prepare_guest_files() {
    mkdir -p opt/telemt-web-manager/lib mnt/source mnt/evidence
    cp /src/telemt-web-manager.sh opt/telemt-web-manager/telemt-web-manager.sh
    cp /src/lib/safety.py opt/telemt-web-manager/lib/safety.py
    chmod 0755 opt/telemt-web-manager/telemt-web-manager.sh
    chmod 0644 opt/telemt-web-manager/lib/safety.py
    if [[ $family == 24.04 ]]; then
        mkdir -p root/previous/lib
        cp "$boot_logs/telemt-web-manager.sh" root/previous/
        cp "$boot_logs/safety.py" root/previous/lib/
        (cd root/previous && sha256sum --check --strict <<'SUMS'
58bf10c6548f859d3f7c024b8fe0ce14eb673bb9d84d3015caab0cb044cd8a1e  telemt-web-manager.sh
9e1c018ae8e6c0598887e21346786ffebc0b76abb242f22998e583ac905ece1a  lib/safety.py
SUMS
        )
    fi
    cat >etc/systemd/system/twm-universal-tests.service <<'UNIT'
[Unit]
Wants=network-online.target
After=basic.target network-online.target telemt.service
[Service]
Type=simple
ExecStartPre=/bin/mount -t 9p -o trans=virtio,version=9p2000.L,ro source /mnt/source
ExecStartPre=/bin/mount -t 9p -o trans=virtio,version=9p2000.L,ro evidence /mnt/evidence
ExecStart=/usr/bin/python3 /mnt/source/tests/update_boot_guest.py
TimeoutStartSec=1200
RuntimeMaxSec=1200
UMask=0077
StandardOutput=journal+console
StandardError=journal+console
[Install]
WantedBy=multi-user.target
UNIT
    mkdir -p etc/systemd/system/multi-user.target.wants
    ln -sf /dev/null etc/systemd/system/systemd-networkd-wait-online.service
    ln -s ../twm-universal-tests.service etc/systemd/system/multi-user.target.wants/twm-universal-tests.service
    rm -f etc/machine-id
}

prepare_output_dir() {
    mkdir -p "/work/boot-$family"
    # Docker creates guest artifacts as root; let the host runner unlink its own
    # private VM disk after validation without sudo or permissive directory modes.
    chmod 0700 "/work/boot-$family"
    chown --reference=/work "/work/boot-$family"
}

partition_disk() {
    # A real partition-backed root reproduces systemd resolving filesystem vda1
    # to backing device vda for IOWriteBandwidthMax; no additional VM is needed.
    python3 - "/work/boot-$family/disk.img" <<'PY'
import struct
import sys
with open(sys.argv[1], 'r+b') as disk:
    mbr=bytearray(512)
    mbr[446:462]=struct.pack('<B3sB3sII',0x80,b'\xff'*3,0x83,b'\xff'*3,2048,6*1024**3//512-2048)
    mbr[510:512]=b'\x55\xaa'
    disk.write(mbr)
PY
}

boot_stage direct-https 'Package default and implicit/explicit sites, direct HTTPS, ACME, busy 7444' python3 -B /src/tests/test_nginx_direct.py
boot_stage dependencies 'Install menu and APT fixtures' python3 -B -m unittest discover -s /src/tests -p test_dependencies.py
boot_stage guest-workdir 'mkdir guest root' mkdir -p /tmp/twm-guest
cd /tmp/twm-guest
boot_stage rootfs-extract 'tar -xf guest rootfs' tar -xf "/work/rootfs-$family.tar"
boot_stage initramfs-modules 'append guest initramfs modules' configure_initramfs
boot_stage initramfs 'chroot update-initramfs -u -k all' chroot /tmp/twm-guest update-initramfs -u -k all
boot_stage guest-files 'copy manager files and prepare systemd test unit' prepare_guest_files
boot_stage guest-output 'mkdir, chmod and chown guest output directory' prepare_output_dir
boot_stage kernel-copy 'cp vmlinuz' cp boot/vmlinuz-*-"$flavor" "/work/boot-$family/vmlinuz"
boot_stage initrd-copy 'cp initrd.img' cp boot/initrd.img-*-"$flavor" "/work/boot-$family/initrd.img"
boot_stage disk-create 'truncate -s 6G' truncate -s 6G "/work/boot-$family/disk.img"
boot_stage disk-partition 'python3 write disk partition table' partition_disk
boot_stage disk-format 'mke2fs ext4 with partition offset and guest root' \
    mke2fs -q -t ext4 -b 4096 -F -E offset=1048576 -d /tmp/twm-guest \
        "/work/boot-$family/disk.img" 1572608
