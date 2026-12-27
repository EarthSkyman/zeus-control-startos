# Zeus Control for StartOS

**[Download the v1.3.0 pre-release](https://github.com/EarthSkyman/zeus-control-startos/releases/tag/v1.3.0) · StartOS package 1.3.0:1**

Use a disposable, unfunded XBT node only. The package still carries its development warning. This is a manual sideload for StartOS 0.4.3. It has no marketplace listing.

## Install

1. On the same StartOS server, run a synchronized Bitcoin BLAKE2b (XBT) backend and one unlocked Lightning service from the table below. The tested Knots package was `#knots:29.5.1:14`. Keep your Lightning recovery material separate.
2. Download `zeus-control_x86_64.s9pk` for Intel or AMD, or `zeus-control_aarch64.s9pk` for ARM64. [Verify the file and publisher](VERIFY.md) before installation. Only x86-64 has full appliance testing.
3. In the StartOS web interface, open **Sideload**, select the file and review the service, signer and version before choosing **Install**. Stop if the identity or file differs from what you verified.
4. Open **Zeus Control → Actions → Connect XBT node**. Select the local service, enter its Lightning public key and the Zeus HTTPS hostname including any nonstandard port. Leave **Enable wallet operations including spending** off. Save the generated password securely.
5. Start Zeus Control, open its HTTPS interface and sign in. Check that the dashboard shows the expected node. Running the connection action again resets the password. A different node requires separate Zeus storage.

The connection needs no SSH, seed import or manual credential copying. Use StartOS for service updates.

## Supported test configurations

| Service | Package target | Connection |
| --- | --- | --- |
| [Core Lightning](https://github.com/privkeyio/cln-startos/tree/58e5b1ee2da9df1ba1ac5a7ff3b92a6da3e4ade4) | c-lightning #blake:26.6.10:6 | Read-only public/rpc mount, full-control Unix socket |
| [Lightning Fork](https://github.com/paulscode/lightning-fork-startos/tree/bd2ac77cf724765184420d5dad79f2f893595c7f) | lightning-fork 0.21.8-beta.24.9.1:0 | Container IP, REST 8080, TLS certificate and admin macaroon |

The relay forwards encrypted REST bytes from the application loopback port to Lightning Fork. The signed client validates TLS against the service certificate. The adapter checks the node key, XBT build, network, checkpoint and synchronization. The SHA-256 chain is unsupported. Missing credentials, mismatched pins or a locked wallet can prevent startup. Check the selected package, key and sync first. Never bypass these checks.

The LND service exposes directories. The startup helper can read the mainnet directory, including sensitive wallet files. It imports only the macaroon and public certificate into runtime storage and drops privileges. Both interfaces grant full control even with read-only mounts. The optional management switch controls application writes and cannot constrain a compromised package. Use only a trusted HTTPS hostname and keep other controllers stopped. StartOS manages node settings, restarts and upgrades. Integration API and key administration stay unavailable remotely.

## Build in a disposable packaging workspace

Install Docker with Buildx, Node 22, npm, jq, Git and start-cli 3.0.0. Initialize the parent workspace with `start-cli s9pk init-workspace` before cloning. From this checkout run the following on the matching architecture.

```sh
docker buildx create --use --driver docker-container --name zeus-builder
npm ci
make x86_64   # or make aarch64 on ARM64
```

The build pins the upstream Debian payload by commit and SHA-256, checks its detached signature with the bundled public key and extracts the application into an Ubuntu 24.04 image. Verify the key independently against upstream before building. The package build key is separate from the Zeus application release key. CI uses disposable build keys. Never use these identities for release upgrades.

## Validation and recovery

[Public checks and test scope](VERIFY.md) cover the signed packages, separate source builds and the limits of the appliance tests.

Stop Zeus before backup. The volume policy excludes connection settings, login credentials, remembered devices and the management flag. Run Connect XBT node again after restore with the same node. A changed LND certificate requires reviewed re-enrollment. Keep independent native Lightning recovery material.

## Sources

Adapted from [Start9's Hello World package](https://github.com/Start9Labs/hello-world-startos/tree/c38bef2f7b9bacf02d5e1608bdf4b8a4a7c50f43) under the [MIT license](LICENSE). Zeus Control and its test helpers are covered by the [upstream MIT notice](notices/Zeus-MIT.txt). The extracted payload retains the Lightning Fork license.
