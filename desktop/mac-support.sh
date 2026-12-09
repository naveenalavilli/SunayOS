#!/usr/bin/env bash
set -euo pipefail

case "${1:-}" in
  ""|--plan) ;;
  *) echo "Usage: bash desktop/mac-support.sh [--plan]" >&2; exit 2 ;;
esac

model=
if [[ -r /sys/class/dmi/id/product_name ]]; then
  read -r model < /sys/class/dmi/id/product_name
fi
case "$model" in
  MacBookAir6,1|MacBookAir6,2) ;;
  *) echo "Mac support: this machine does not match the MacBook Air 6,1 or 6,2 profile."; exit 0 ;;
esac

packages=(mbpfan)
camera=false
for device in /sys/bus/pci/devices/*; do
  [[ -r "$device/vendor" && -r "$device/device" ]] || continue
  read -r vendor < "$device/vendor"
  read -r id < "$device/device"
  case "$vendor:$id" in
    0x14e4:0x43a0)
      packages+=(broadcom-sta-dkms "linux-headers-$(uname -r)")
      ;;
    0x14e4:0x1570) camera=true ;;
  esac
done

printf 'Mac support (%s): %s\n' "$model" "${packages[*]}"
if [[ "$camera" == true ]]; then
  echo "FaceTime HD camera detected. Its out-of-tree driver and firmware require separate setup."
fi
if [[ "${1:-}" == --plan ]]; then
  exit 0
fi

sudo apt-get update
sudo apt-get install -y "${packages[@]}"
