FROM ubuntu:24.04 AS verified
RUN apt-get update -qq && apt-get install -y --no-install-recommends curl ca-certificates openssl
COPY release.pem /key.pem
RUN set -eu; arch=$(dpkg --print-architecture); \
    case "$arch" in \
      amd64) sha=6bb310bdc4f72c63fa1be2d22d7c28e2965bd488931c356bf68e4e3a00224122;; \
      arm64) sha=cca4426a90f84252382927e148ba8e9b660ab3b213fca3e88981f6f4c7e0248b;; \
      *) exit 1;; esac; \
    base="https://raw.githubusercontent.com/EarthSkyman/zeus-control/5cfb6521fd9bb1d947f9214e59403738baba0654/zeus-control_1.2.0_${arch}.deb"; \
    for suffix in '' .sig; do curl --proto '=https' -fsSL --retry 5 --max-time 180 "$base$suffix" -o "/app.deb$suffix"; done; \
    echo "$sha  /app.deb" | sha256sum -c -; \
    openssl pkeyutl -verify -rawin -pubin -inkey /key.pem -in /app.deb -sigfile /app.deb.sig; \
    dpkg-deb -x /app.deb /opt/signed; cmp /key.pem /opt/signed/usr/lib/zeus-control/release.pem
FROM ubuntu:24.04
RUN apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    age python3 python3-cryptography openssh-client openssl ca-certificates libpq5 libsqlite3-0 libsodium23 libgmp10 libseccomp2 libevent-2.1-7t64 libevent-pthreads-2.1-7t64 libzmq5 libunwind8 util-linux \
    && useradd --uid 1100 --home-dir /data/operator --no-create-home zeusapp && rm -rf /var/lib/apt/lists/*
COPY --from=verified /opt/signed/usr/lib/zeus-control /usr/lib/zeus-control
COPY --chmod=755 start-zeus /usr/local/bin/start-zeus
COPY --chmod=644 adapter.py /opt/adapter.py
COPY --chmod=644 provision.py /opt/provision.py
CMD ["/usr/local/bin/start-zeus"]
