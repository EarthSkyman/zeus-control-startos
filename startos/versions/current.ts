import { IMPOSSIBLE, VersionInfo } from '@start9labs/start-sdk'

export const current = VersionInfo.of({
  version: '1.3.0:1',
  releaseNotes: {
    en_US:
      'Use signed Zeus Control 1.3.0 with expanded Auto Rebalance and Auto Fees inputs. Review spending limits before enabling schedules.',
  },
  migrations: {
    up: async ({ effects }) => {},
    down: IMPOSSIBLE,
  },
})
