# Zeus Control for StartOS

**Unreleased development build · 1.2.0:2** · [Build checks](../../actions/workflows/check.yml) · [StartOS guest checks](../../actions/workflows/vm.yml)

Connect one existing XBT service on the same StartOS 0.4.3 server through [Connect XBT node](instructions.md). No SSH, external node, seed import or manual credential copying. Use disposable nodes only. Marketplace installation and appliance lifecycle validation remain pending.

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

Native builds target x86-64 and ARM64. The x86-64 VM job boots the pinned StartOS kernel and filesystem with a dedicated test init and no network device. It runs synthetic CLN and Lightning Fork regtests against the extracted image. It does not install the community packages via StartOS, test the proxy or exercise mainnet enrollment. Review the final job status and markers before interpreting results.

Stop Zeus before backup. The volume policy excludes connection settings, login credentials, remembered devices and the management flag. Run Connect XBT node again after restore with the same node. A changed LND certificate requires reviewed re-enrollment. Keep independent native Lightning recovery material.

## Sources

Adapted from [Start9's Hello World package](https://github.com/Start9Labs/hello-world-startos/tree/c38bef2f7b9bacf02d5e1608bdf4b8a4a7c50f43) under the [MIT license](LICENSE). Zeus Control and its test helpers are covered by the [upstream MIT notice](notices/Zeus-MIT.txt). The extracted payload retains the Lightning Fork license.
