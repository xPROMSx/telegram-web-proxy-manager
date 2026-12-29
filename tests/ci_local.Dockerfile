# syntax=docker/dockerfile:1
FROM ubuntu:24.04
RUN --mount=type=secret,id=system_ca,required=true,mode=0444,target=/run/secrets/system-ca.pem \
    --mount=type=bind,source=tests/ci_apt.sh,target=/tmp/ci_apt.sh \
    bash /tmp/ci_apt.sh --image git sudo gpg gpg-agent procps dnsutils systemd \
    shellcheck jq nginx libnginx-mod-stream iptables nftables conntrack certbot passwd \
    iproute2 util-linux curl python3 python3-yaml openssl ca-certificates && \
    echo 'ubuntu ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/ubuntu && \
    chmod 0440 /etc/sudoers.d/ubuntu
USER ubuntu
WORKDIR /src
ENV PYTHONDONTWRITEBYTECODE=1
