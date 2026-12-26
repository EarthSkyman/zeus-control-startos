import { sdk } from "./sdk";
import { binding } from "./actions";

export const dependencies = sdk.Dependencies.of()
  .addDependency(
    sdk.Dependency.optional("c-lightning", {
      description: { en_US: "XBT Core Lightning RPC socket" },
      metadata: {
        title: "Core Lightning (BLAKE2b)",
        icon: "https://raw.githubusercontent.com/privkeyio/cln-startos/master/icon.png",
      },
      versionRange: "=#blake:26.6.10:6",
      kind: "running",
      healthChecks: [],
      enabled: async () => (await binding())?.backend === "cln",
    }),
  )
  .addDependency(
    sdk.Dependency.optional("lightning-fork", {
      description: { en_US: "XBT Lightning Fork REST" },
      metadata: {
        title: "Lightning Fork",
        icon: "https://raw.githubusercontent.com/paulscode/lightning-fork-startos/master/icon.png",
      },
      versionRange: "=0.21.8-beta.24.9.1:0",
      kind: "running",
      healthChecks: ["lnd"],
      enabled: async () => (await binding())?.backend === "lnd",
    }),
  );
