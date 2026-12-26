#!/bin/bash
set -euo pipefail
ls -l /dev/kvm
cd "$RUNNER_TEMP"
curl -fLsS --retry 3 https://startos-images.nyc3.cdn.digitaloceanspaces.com/v0.4.3/startos-0.4.3-3b46d63_x86_64.iso -o start.iso
echo 'fe98340d9fce7295ea9c8db3b93843c330f4108a2e4b79df5533bf8a19601ecb  start.iso' | sha256sum -c
mkdir iso
sudo mount -o ro,loop start.iso iso
sudo apt-get update -qq
sudo apt-get install -y -qq --no-install-recommends qemu-system-x86 squashfs-tools
sudo unsquashfs -ll iso/live/filesystem.squashfs | grep -E '(/startd$|/startos$|\.squashfs$|/start-cli$|/startbox$|/startos-.*img$)' |head -20 || true
truncate -s 14G vm.img
mkfs.ext4 -q vm.img
mkdir guest
sudo mount -o loop vm.img guest
sudo unsquashfs -no-progress -f -d guest iso/live/filesystem.squashfs
if ! test -x guest/usr/bin/start-container; then
    sudo unsquashfs -no-progress -d runtime guest/usr/lib/startos/container-runtime/rootfs.squashfs usr/bin/start-container
    sudo install -m755 runtime/usr/bin/start-container guest/usr/bin/start-container
fi
sudo cp "$GITHUB_WORKSPACE/ci/vm-init" guest/vm-init
sudo chmod +x guest/vm-init
sudo mkdir guest/lab
sudo tar -xf root.tar -C guest/lab
sudo cp lab.tar guest/lab.tar
sudo umount guest
sudo timeout 650 qemu-system-x86_64 -accel kvm -cpu host -smp 3 -m 5G -nic none -display none -serial file:serial -no-reboot \
  -kernel iso/live/vmlinuz -initrd iso/live/initrd.img -append 'root=/dev/vda rw init=/vm-init console=ttyS0 panic=1 quiet' \
  -drive file=vm.img,format=raw,if=virtio
grep -a '^ZEUS ' serial || true
tr -d '\r' < serial | grep -ax 'ZEUS ALL-CHECKS-COMPLETE' || { tail -20 serial |grep -aE 'Kernel panic|VFS:|ALERT|not found|mount:|error|failed' || true; exit 1; }
