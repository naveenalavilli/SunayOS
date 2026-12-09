#!/usr/bin/env bash
set -euo pipefail

media=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
profile=$(<"$media/profile")
case "$profile" in
  standard|lite) ;;
  *) echo "Invalid Sunay OS media profile." >&2; exit 2 ;;
esac
if (( EUID == 0 )); then
  echo "Run setup from your normal desktop account. The installer will request sudo for apt." >&2
  exit 1
fi

# pip may need to write package metadata even when the source comes from read-only media.
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
cp -r -- "$media/sunay-voice" "$media/desktop" "$stage/"
bash "$stage/desktop/setup.sh" "$profile" "$@"
