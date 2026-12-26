import { sdk } from "./sdk";
import { selectedBackend } from "./actions";

export const dependencies = sdk.Dependencies.of()
  .addDependency(
    sdk.Dependency.optional("c-lightning", {
      description: { en_US: "XBT Core Lightning RPC socket" },
      metadata: {
        title: "Core Lightning (BLAKE2b)",
        icon: "https://raw.githubusercontent.com/privkeyio/cln-startos/58e5b1ee2da9df1ba1ac5a7ff3b92a6da3e4ade4/icon.svg",
      },
      versionRange: "=#blake:26.6.10:6",
      kind: "running",
      healthChecks: [],
      enabled: async ({ effects }) =>
        (await selectedBackend.const(effects)) === "cln",
    }),
  )
  .addDependency(
    sdk.Dependency.optional("lightning-fork", {
      description: { en_US: "XBT Lightning Fork REST" },
      metadata: {
        title: "Lightning Fork",
        icon: "https://raw.githubusercontent.com/paulscode/lightning-fork-startos/bd2ac77cf724765184420d5dad79f2f893595c7f/icon.png",
      },
      versionRange: "=0.21.8-beta.24.9.1:0",
      kind: "running",
      healthChecks: ["lnd"],
      enabled: async ({ effects }) =>
        (await selectedBackend.const(effects)) === "lnd",
    }),
  );
