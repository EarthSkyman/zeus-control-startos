import { IMPOSSIBLE, VersionInfo } from '@start9labs/start-sdk'

export const current = VersionInfo.of({
  version: '1.2.0:3',
  releaseNotes: {
    en_US:
      'Negotiate HTTP/1.1 with the dashboard, preserve service identity across updates and require fresh dashboard access after restore.',
  },
  migrations: {
    up: async ({ effects }) => {},
    down: IMPOSSIBLE,
  },
})
