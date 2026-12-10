#!/usr/bin/env bash
set -euo pipefail

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
profile=${1:-}
if [[ -z "$profile" ]]; then
  read -r -p "Choose an edition [standard/lite]: " profile || exit 1
fi
case "$profile" in
  standard|lite) ;;
  *) echo "Choose either standard or lite." >&2; exit 2 ;;
esac

args=("$profile")
read -r -p "Include developer apps? [y/N] " developer || exit 1
[[ "$developer" =~ ^[Yy]$ ]] && args+=(--developer)
read -r -p "Install the local voice assistant? [Y/n] " voice || exit 1
[[ "$voice" =~ ^[Nn]$ ]] && args+=(--without-voice)

bash "$root/desktop/setup.sh" "${args[@]}" --plan
read -r -p "Install this selection? [y/N] " confirm || exit 1
if [[ ! "$confirm" =~ ^[Yy]$ ]]; then
  echo "Setup canceled."
  exit 0
fi
bash "$root/desktop/setup.sh" "${args[@]}"
echo "Open the Sunay documentation hub for first-run checks and support."
