#!/bin/bash
# Run from the wrapper checkout in a disposable Ubuntu runner with upstream checked out.
set -euo pipefail
case "$1" in
 x86_64) sha=289c76f8d6c6917774d7835befc2d1d6d10b7ca455b0fbc26f6467d4bda086f6
   root=ZRz+lDtyMu9otiP2v/WjUiwMUVHyESWAneDEXOb8qiI ;;
 aarch64) sha=9030a851c33568bb2e29ad8e995ce1d410453aafed52efd196698b41d58d50b3
   root=/tl9PXgE1qxxIFpIzRU30Ynt99O/0qkr1CSwfCojB0g ;;
 *) exit 2 ;;
esac
test "$(uname -m)" = "$1"
file="zeus-control_$1.s9pk"
base=https://raw.githubusercontent.com/EarthSkyman/zeus-control-startos/9245b2c748ab19a37e04ba3365874925b37cb570
curl -fsSL --retry 5 "$base/$file" -o "$file"
grep -F -e "  $file" -e '  publisher.pem' SHA256SUMS | sha256sum --strict -c
cli="$RUNNER_TEMP/start-cli"
curl -fsSL --retry 5 "https://github.com/Start9Labs/start-os/releases/download/start-cli/v3.0.0/start-cli_$1-linux" -o "$cli"
echo "$sha  $cli" | sha256sum -c
chmod +x "$cli"
"$cli" s9pk inspect "$file" manifest | jq -e '.id=="zeus-control" and .version=="1.3.0:1" and .gitHash=="3a93b9ba69e2f8ba27f557639b56449c3570315d"'
"$cli" s9pk inspect "$file" commitment | jq -e --arg root "$root" '.rootSighash==$root and .rootMaxsize==574'
sudo apt-get update -qq
sudo apt-get install -y -qq squashfs-tools
"$cli" s9pk inspect "$file" cat "images/$1/zeus-control.squashfs" > "$RUNNER_TEMP/root.squashfs"
dest="$RUNNER_TEMP/rootfs"
sudo unsquashfs -no-progress -d "$dest" "$RUNNER_TEMP/root.squashfs"
cmp release.pem upstream/packaging/release.pem
for src in upstream/*.py upstream/options.json upstream/static/*; do
  sudo cmp "$src" "$dest/usr/lib/zeus-control/${src#upstream/}"
done
sudo cmp adapter.py "$dest/opt/adapter.py"
sudo cmp provision.py "$dest/opt/provision.py"
sudo cmp start-zeus "$dest/usr/local/bin/start-zeus"
sudo tar -C "$dest" -cf - . | docker import - zeus-under-test
