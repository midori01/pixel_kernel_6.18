#!/usr/bin/env bash
# check_partitions.sh <partitions> <prebuilts>: the images must hold exactly the prebuilt modules and device trees
set -euo pipefail
partitions=$(realpath "$1") prebuilts=$(realpath "$2")
tmp=$(mktemp -d)
cd "$tmp"
mkdir vendor_dlkm system_dlkm vendor_kernel_boot

for part in vendor_dlkm system_dlkm; do
  debugfs -R "rdump /lib/modules $part" "$partitions/$part.img" 2> /dev/null
done

# Vendor boot image v4 with 2 KiB pages: header (2 pages), ramdisk, device trees
image="$partitions/vendor_kernel_boot.img"
field() { od -An -tu4 -j"$1" -N4 "$image" | tr -d ' '; }
[ "$(head -c 8 "$image") $(field 8) $(field 12)" = "VNDRBOOT 4 2048" ]
ramdisk=$(field 24)
tail -c +4097 "$image" > body
head -c "$ramdisk" body | lz4 -dc | cpio -idm --quiet -D vendor_kernel_boot
tail -c +$(((ramdisk + 2047) / 2048 * 2048 + 1)) body > trees
cmp <(head -c "$(field 2100)" trees) <(cat "$prebuilts"/lga-a0.dtb "$prebuilts"/lga-b0.dtb)
cmp -n "$(stat -c %s "$prebuilts/dtbo.img")" "$partitions/dtbo.img" "$prebuilts/dtbo.img"

for part in vendor_dlkm system_dlkm vendor_kernel_boot; do
  find "$part" -name '*.ko' > modules
  [ -s modules ]
  while read -r module; do cmp "$module" "$prebuilts/$(basename "$module")"; done < modules
  load=$(find "$part" -name modules.load)
  diff <(sed 's|.*/||' "$load") <(sed 's|.*/||' "$prebuilts/$part.modules.load")
  diff <(sed 's|.*/||' modules | sort) <(sed 's|.*/||' "$load" | sort)
  echo "$part: $(wc -l < modules) modules identical to the prebuilts"
done
rm -r "$tmp"
