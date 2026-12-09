#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 4 || ! "$1" =~ ^(standard|lite)$ || ! "$3" =~ ^[[:xdigit:]]{64}$ ]]; then
  echo "Usage: bash iso/build.sh standard|lite BASE.iso BASE_SHA256 OUTPUT.iso" >&2
  exit 2
fi

profile=$1
base=$(realpath -- "$2")
digest=${3,,}
output=$(realpath -m -- "$4")
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
command -v xorriso >/dev/null || { echo "Install xorriso first." >&2; exit 1; }
if [[ -e "$output" || -L "$output" || -e "$output.sha256" || -L "$output.sha256" ]]; then
  echo "Choose an unused output path." >&2
  exit 1
fi

actual=$(sha256sum < "$base")
if [[ ${actual%% *} != "$digest" ]]; then
  echo "Base ISO checksum mismatch." >&2
  exit 1
fi

stage=$(mktemp -d -- "$(dirname -- "$output")/.sunay-build.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
mkdir -p "$stage/payload/sunay-voice"
voice="$root/sunay-voice"
cp -r -- "$voice"/{sunay_voice,scripts,services,README.md,pyproject.toml} "$stage/payload/sunay-voice/"
cp -r -- "$root/desktop" "$stage/payload/"
cp -- "$root/LICENSE" "$stage/payload/"
find "$stage/payload" -type d -name __pycache__ -prune -exec rm -r -- {} +
printf '%s\n' "$profile" > "$stage/payload/profile"
cp -- "$root/iso/setup.sh" "$stage/payload/setup.sh"
find "$stage/payload" -type f -name '*.sh' -exec sed -i 's/\r$//' {} +

xorriso -abort_on FAILURE -stdio_sync end -indev "$base" -outdev "$stage/image.iso" \
  -map "$stage/payload" /sunay \
  -boot_image any replay -commit

boot_report=$(xorriso -abort_on FAILURE -indev "$stage/image.iso" -report_el_torito plain)
if [[ "$boot_report" != *"El Torito boot img"* ]]; then
  echo "The output image has no El Torito boot entry." >&2
  exit 1
fi
xorriso -abort_on FAILURE -indev "$stage/image.iso" \
  -osirrox on -extract /sunay/profile "$stage/verified-profile"
cmp "$stage/payload/profile" "$stage/verified-profile"
hash=$(sha256sum < "$stage/image.iso")
printf '%s  %s\n' "${hash%% *}" "$(basename -- "$output")" > "$stage/image.sha256"
ln -- "$stage/image.iso" "$output"
ln -- "$stage/image.sha256" "$output.sha256"
