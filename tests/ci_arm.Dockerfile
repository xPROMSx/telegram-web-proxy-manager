# syntax=docker/dockerfile:1
# The existing 24.04 qemu-user contract needs no kernel, systemd or boot disk.
ARG UBUNTU_VERSION=24.04
FROM ubuntu:${UBUNTU_VERSION}
RUN --mount=type=secret,id=system_ca,mode=0444,target=/run/secrets/system-ca.pem \
    --mount=type=bind,source=tests/ci_apt.sh,target=/tmp/ci_apt.sh \
    bash /tmp/ci_apt.sh --image \
    ca-certificates bash python3 util-linux openssl qemu-user libc6-arm64-cross libgcc-s1-arm64-cross && \
    rm -rf /var/lib/apt/lists/*
RUN mkdir -p /lib/aarch64-linux-gnu && \
    ln -s /usr/aarch64-linux-gnu/lib/ld-linux-aarch64.so.1 /lib/ld-linux-aarch64.so.1 && \
    for library in libc.so.6 libm.so.6 libgcc_s.so.1; do \
        ln -s /usr/aarch64-linux-gnu/lib/$library /lib/aarch64-linux-gnu/$library; done
