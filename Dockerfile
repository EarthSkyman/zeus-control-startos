FROM ubuntu:24.04 AS verified
RUN apt-get update -qq && apt-get install -y --no-install-recommends curl ca-certificates openssl
COPY release.pem /key.pem
RUN set -eu; arch=$(dpkg --print-architecture); \
    case "$arch" in \
      amd64) sha=b1fa79c269ac9690ec6f44050fce8792fedda9263070d183cba0085b7229ef3b;; \
      arm64) sha=5a16e454c656c017d364de345246632ca1bddc1e9b452d8b4f4d7a558f1a053c;; \
      *) exit 1;; esac; \
    base="https://raw.githubusercontent.com/EarthSkyman/zeus-control/96d4888203703d704e72d08c1a912b3a9760fa74/zeus-control_1.3.0_${arch}.deb"; \
    for suffix in '' .sig; do curl --proto '=https' -fsSL --retry 5 --max-time 180 "$base$suffix" -o "/app.deb$suffix"; done; \
    echo "$sha  /app.deb" | sha256sum -c -; \
    openssl pkeyutl -verify -rawin -pubin -inkey /key.pem -in /app.deb -sigfile /app.deb.sig; \
    dpkg-deb -x /app.deb /opt/signed; cmp /key.pem /opt/signed/usr/lib/zeus-control/release.pem
FROM ubuntu:24.04
RUN apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    age python3 python3-cryptography socat openssl ca-certificates libpq5 libsqlite3-0 libsodium23 libgmp10 libseccomp2 libevent-2.1-7t64 libevent-pthreads-2.1-7t64 libzmq5 libunwind8 util-linux \
    && useradd --uid 1100 --home-dir /data/operator --no-create-home zeusapp && rm -rf /var/lib/apt/lists/*
COPY --from=verified /opt/signed/usr/lib/zeus-control /usr/lib/zeus-control
COPY --chmod=755 start-zeus /usr/local/bin/start-zeus
COPY --chmod=644 adapter.py /opt/adapter.py
COPY --chmod=644 provision.py /opt/provision.py
CMD ["/usr/local/bin/start-zeus"]
