import { binding } from "./actions";
import { i18n } from "./i18n";
import { sdk } from "./sdk";
import { uiPort } from "./utils";

export const main = sdk.setupMain(async ({ effects }) => {
  const spec = await binding();
  if (!spec) throw new Error("Run Connect XBT node in Actions first.");
  let mounts = sdk.Mounts.of().mountVolume({
    volume: sdk.volumes.main,
    subpath: null,
    mountpoint: "/data",
    readonly: false,
  });
  let ip = "";
  if (spec.backend === "cln") {
    mounts = mounts.mountDependency({
      dependencyId: "c-lightning",
      volumeId: "public",
      subpath: "rpc",
      mountpoint: "/mnt/rpc",
      readonly: true,
      idmap: [{ fromId: 0, toId: 1100 }],
    });
  } else {
    ip =
      (await sdk
        .getContainerIp(effects, { packageId: "lightning-fork" })
        .const()) || "";
    if (!ip) throw new Error("Start Lightning Fork and unlock the wallet.");
    for (const [subpath, mountpoint] of [
      ["public", "/mnt/tls"],
      ["data/chain/bitcoin/mainnet", "/mnt/auth"],
    ]) {
      mounts = mounts.mountDependency({
        dependencyId: "lightning-fork",
        volumeId: "main",
        subpath,
        mountpoint,
        readonly: true,
      });
    }
  }
  return sdk.Daemons.of(effects).addDaemon("primary", {
    subcontainer: sdk.SubContainer.of(
      effects,
      { imageId: "zeus-control" },
      mounts,
      "zeus-control-sub",
    ),
    exec: { command: ["/usr/local/bin/start-zeus"], env: { LND_IP: ip } },
    ready: {
      display: i18n("Web Interface"),
      fn: () =>
        sdk.healthCheck.checkPortListening(effects, uiPort, {
          successMessage: i18n("The web interface is ready"),
          errorMessage: i18n("The web interface is not ready"),
        }),
    },
    requires: [],
  });
});
