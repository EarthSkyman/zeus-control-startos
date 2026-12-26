import { setupManifest } from '@start9labs/start-sdk'
import { long, short } from './i18n'

export const manifest = setupManifest({
  id: 'zeus-control',
  title: 'Zeus Control',
  license: 'MIT',
  packageRepo: 'https://github.com/EarthSkyman/zeus-control-startos',
  upstreamRepo: 'https://github.com/EarthSkyman/zeus-control',
  marketingUrl: 'https://github.com/EarthSkyman/zeus-control',
  donationUrl: null,
  description: { short, long },
  volumes: ['main'],
  virtualNetworking: true,
  images: {
    'zeus-control': {
      source: { dockerBuild: {} },
      arch: ['x86_64', 'aarch64'],
    },
  },
})
