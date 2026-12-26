import { sdk } from "./sdk";

// Run Connect XBT node after a restore.
export const { createBackup, restoreInit } = sdk.setupBackups(async () =>
  sdk.Backups.ofVolumes("main").setOptions({
    exclude: [
      "binding.json",
      "binding.json.tmp",
      "operator/connection",
      "operator/.local/share/zeus-control/password",
      "operator/.local/share/zeus-control/token",
      "operator/.local/share/zeus-control/remembered-devices.json",
      "operator/.local/share/zeus-control/enabled",
    ],
  }),
);
