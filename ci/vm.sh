#!/bin/bash
set -euo pipefail
ls -l /dev/kvm
cd "$RUNNER_TEMP"
curl -fLsS --retry 3 https://startos-images.nyc3.cdn.digitaloceanspaces.com/v0.4.3/startos-0.4.3-3b46d63_x86_64.iso -o start.iso
echo 'fe98340d9fce7295ea9c8db3b93843c330f4108a2e4b79df5533bf8a19601ecb  start.iso' | sha256sum -c
mkdir iso
sudo mount -o ro,loop start.iso iso
du -ah iso|sort -rh |head -35 || :
find iso -iname grub.cfg -exec head -60 {} \;
