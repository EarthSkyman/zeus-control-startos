import { sdk } from './sdk'

// Reprovision the tunnel and dashboard credentials after a restore.
export const { createBackup, restoreInit } = sdk.setupBackups(async () =>
  sdk.Backups.ofVolumes('main').setOptions({
    exclude: [
      'operator/connection',
      'operator/.local/share/zeus-control/password',
      'operator/.local/share/zeus-control/token',
      'operator/.local/share/zeus-control/remembered-devices.json',
      'operator/.local/share/zeus-control/enabled',
    ],
  }),
)
