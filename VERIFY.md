# Verify StartOS 1.3.0:1

Download the package for your CPU, [SHA256SUMS](SHA256SUMS) and [publisher.pem](publisher.pem) into an empty directory. Confirm the publisher fingerprint and the expected package hash through a separately trusted channel. Files from one GitHub account alone cannot establish identity.

The SHA-256 of the exact StartOS public PEM file is `dcf0400f4bc282125b2c577c6274008db8678908e54dd5f067564a8aa7b7e596`. Preserve its final blank line. The Linux application uses a different key in `release.pem`.

On Linux, set the filename for your architecture and run the following. The two checksum lines must both say OK. The last two commands require Start9 start-cli 3.0.0.

```sh
file=zeus-control_x86_64.s9pk  # use zeus-control_aarch64.s9pk for ARM64
grep -F -e "  $file" -e '  publisher.pem' SHA256SUMS | sha256sum --strict -c
start-cli s9pk inspect "$file" manifest
start-cli s9pk inspect "$file" commitment
```

Look for service `zeus-control`, version `1.3.0:1`, rootMaxsize 574 and the matching rootSighash below.

| CPU | rootSighash |
| --- | --- |
| x86-64 | `ZRz+lDtyMu9otiP2v/WjUiwMUVHyESWAneDEXOb8qiI` |
| ARM64 | `/tl9PXgE1qxxIFpIzRU30Ynt99O/0qkr1CSwfCojB0g` |

The signed files carry a temporary build signature and a separate publisher endorsement. A checksum checks the bytes. A commitment identifies the archive contents. Review the publisher in StartOS before trusting the application. Stop on a mismatch or if you cannot establish trust. The package can access full node credentials even with spending disabled.

## What was tested

- [Public native checks](https://github.com/EarthSkyman/zeus-control-startos/actions/runs/52136110432) extract each [frozen package](https://github.com/EarthSkyman/zeus-control-startos/tree/9245b2c748ab19a37e04ba3365874925b37cb570), compare the wrapper entry points and application files with [Zeus source](https://github.com/EarthSkyman/zeus-control/tree/093d8b7fe8359077d1b9e197d498b1c6ca31ff5a), and exercise both Lightning backends on isolated regtest networks. The separate rebuild jobs use disposable keys.
- [Public VM check](https://github.com/EarthSkyman/zeus-control-startos/actions/runs/52136110449) boots a StartOS 0.4.3 kernel and filesystem with a dedicated test init on x86-64. It exercises the extracted image offline. Review each run's conclusion. These workflows can be rerun from Actions.
- In a private, isolated x86-64 appliance test, the graphical manager installed the package before publisher endorsement. The Connect XBT node action ran via the manager CLI. Real CLN and Lightning Fork services used empty wallets and a synchronized XBT snapshot. Each dashboard passed login, identity, synchronization, remote API restrictions and restart checks. Publisher endorsement left the tested archive contents unchanged. This is a maintainer report. The snapshot and appliance logs are private.
- Physical appliances, ARM64 appliance installation, marketplace delivery and funded operation remain untested. No production upgrade path is claimed.

The manifest records the original build revision `3a93b9ba69e2f8ba27f557639b56449c3570315d`. The [public wrapper snapshot](https://github.com/EarthSkyman/zeus-control-startos/tree/9bfc9ff20cbd7223b14dad9db316e1e2de72c555) preserves the corresponding packaging files. A clean rebuild uses a new identity and revision and may resolve newer system packages. Expect different binary hashes.
