# Zeus Control for StartOS

**Unreleased development build · 1.2.0:1** · [Build and backend checks](https://github.com/EarthSkyman/zeus-control-startos/actions/workflows/check.yml)

This package connects the [Zeus Control 1.2.0](https://github.com/EarthSkyman/zeus-control/releases/tag/v1.2.0) dashboard to one existing XBT Core Lightning or XBT Lightning Fork node over SSH. It requires manual configuration of a private StartOS volume. Use a disposable, unfunded node. No Marketplace listing or official signing identity exists for this preview.

## Compatibility

- StartOS 0.4.x packaging, SDK 5.0.1 and start-cli 3.0.0. Native x86-64 and ARM64 builds. Appliance validation is pending.
- The upstream identity checks require XBT mainnet, its block checkpoint and CLN v26.06.10-blake2b.4 or Lightning Fork v0.21.8-beta-blake2b.24.9. Standard Bitcoin CLN and LND services are incompatible.
- The Lightning daemon, chain, node backup and restart policy remain on the external machine. Avoid any other active controller for the same node.
- Use the StartOS HTTPS URL on a trusted network. Dashboard password sessions are required. The remote interface blocks integration API access, MCP, key administration, settings enrollment and the upstream self-updater. Use StartOS packaging for upgrades. Node management writes require a separate local opt-in described below.

## Build in a disposable packaging workspace

Install Docker with Buildx, Node 22, npm, jq, Git and start-cli 3.0.0. Initialize the parent workspace with `start-cli s9pk init-workspace` before cloning. From this checkout run the following on the matching architecture.

```sh
docker buildx create --use --driver docker-container --name zeus-builder
npm ci
make x86_64   # or make aarch64 on ARM64
```

The build pins the upstream Debian payload by commit and SHA-256, checks its detached signature with the bundled public key and extracts the application into an Ubuntu 24.04 image. Verify the key independently against upstream before building. The package build key is separate from the Zeus application release key. CI uses disposable build keys. Never trust a CI build identity for later upgrades.

## Developer provisioning

Use a fresh dedicated test volume. Stop the service and mount its main volume on a trusted development host. Set VOLUME to its absolute path. Create the operator directory owned by UID 1100 with mode 0700. Build the helper from this checkout and set the initial dashboard password in an interactive terminal.

```sh
docker build -t zeus-provision .
docker run --rm -it --network none --user zeusapp -e HOME=/data/operator \
  -v "${VOLUME:?}:/data" zeus-provision python3 -IBS /opt/provision.py
```

Create `operator/connection` under that volume. Make all its directories private (0700), files 0600 and owned by UID 1100. Supply:

- `node.json` with the fields below. The host must match the StartOS browser authority exactly, including any non-default port. Omit the scheme and path.
- `id_ed25519`, a dedicated noninteractive SSH key, and `known_hosts` with the independently verified server host key. Restrict the remote SSH account to the required forwarding destination. No shell is required. Protect this as full node access.
- For CLN, specify the absolute remote socket path and an existing wallet-owned bech32 receiving address.
- For LND, change backend to `lnd`, omit rpc and address, and copy `lnd/tls.cert` and `lnd/data/chain/bitcoin/mainnet/admin.macaroon` into the connection directory. The SSH destination must serve LND REST on loopback port 8080. Enrollment requests a receiving address.

```json
{
  "host": "dashboard.example",
  "target": "operator@node.example",
  "backend": "cln",
  "node": "<compressed public key>",
  "rpc": "/path/to/lightning-rpc",
  "address": "<existing CLN address>"
}
```

Start the service and confirm the expected identity before use. A missing password, failed tunnel, unavailable backend or identity mismatch prevents startup. Leave the upstream management guard disabled for inspection. Creating the empty owner-only file `operator/.local/share/zeus-control/enabled` permits guarded operations including spending. Only do this on an isolated unfunded test node. This guard cannot limit a compromised SSH key or macaroon. Never put secrets into Git or build inputs.

## Tests and recovery

The [workflow](.github/workflows/check.yml) builds each package, inspects the manifest and independently tests the same Dockerfile on each architecture. Tests include browser authentication and API isolation, loopback SSH transport, CLN receive, LND invoices, batch opening, circular payment, fee changes, splice, close and encrypted recovery. The lab permits up to ten seconds for a single fee-policy write to propagate. It uses synthetic funds, separate from the production enrollment checks.

Stop the service before backup. The main volume retains the pinned node configuration and journal. The backup policy excludes the connection directory, login credentials, remembered devices and management flag. Reprovision these after restoring. A dashboard backup cannot restore a Lightning wallet. Keep the node's native recovery material separately. Appliance installation, reverse proxy behavior, volume restore, reboot and upgrades require validation before release.

## Sources

Adapted from [Start9's Hello World package](https://github.com/Start9Labs/hello-world-startos/tree/c38bef2f7b9bacf02d5e1608bdf4b8a4a7c50f43) under the [MIT license](LICENSE). Zeus Control and its test helpers are covered by the [upstream MIT notice](notices/Zeus-MIT.txt). The extracted payload retains the Lightning Fork license.
