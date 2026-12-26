#!/bin/bash
set -euo pipefail
ls -l /dev/kvm
cd "$RUNNER_TEMP"
curl -fLsS --retry 3 https://startos-images.nyc3.cdn.digitaloceanspaces.com/v0.4.3/startos-0.4.3-3b46d63_x86_64.iso -o start.iso
echo '0a7728d4eb7ee1fa10eea06902904bc1e714193b79da461dab0a54242f8313b8  start.iso' | sha256sum -c
mkdir iso
sudo mount -o ro,loop start.iso iso
du -ah iso|sort -rh |head -35 || :
find iso -iname grub.cfg -exec head -60 {} \;
