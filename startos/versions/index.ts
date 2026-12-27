import { current as previous } from './v2'
import { current as r3 } from './v3'
import { current as preview } from './v0'
import { VersionGraph } from '@start9labs/start-sdk'
import { current } from './current'

export const versionGraph = VersionGraph.of({
  current,
  other: [previous, r3, preview],
})
