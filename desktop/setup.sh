#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: bash desktop/setup.sh standard|lite [--developer] [--without-voice] [--plan] [--vscode-deb FILE] [--nabsun-deb FILE]"
}

profile=${1:-}
case "$profile" in
  standard|lite) shift ;;
  -h|--help) usage; exit 0 ;;
  *) usage >&2; exit 2 ;;
esac

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
app_args=("$profile")
install_voice=true
plan=false
while (( $# )); do
  case "$1" in
    --without-voice) install_voice=false; shift ;;
    --plan) plan=true; app_args+=("$1"); shift ;;
    --developer) app_args+=("$1"); shift ;;
    --vscode-deb|--nabsun-deb)
      if (( $# < 2 )); then usage >&2; exit 2; fi
      app_args+=("$1" "$2")
      shift 2 ;;
    *) usage >&2; exit 2 ;;
  esac
done

if [[ "$plan" == true ]]; then
  bash "$root/desktop/install-apps.sh" "${app_args[@]}"
  bash "$root/desktop/mac-support.sh" --plan
  if [[ "$install_voice" == true ]]; then
    printf 'Voice: Sunay Voice (%s), with local inference\n' "$profile"
  else
    echo "Voice: skipped"
  fi
  exit 0
fi

if [[ ! -r /etc/os-release ]]; then
  echo "Run setup on an installed Ubuntu or Xubuntu desktop." >&2
  exit 1
fi
source /etc/os-release
if [[ "${ID:-}" != ubuntu ]]; then
  echo "Run setup on an installed Ubuntu or Xubuntu desktop." >&2
  exit 1
fi

bash "$root/desktop/mac-support.sh"
bash "$root/desktop/install-apps.sh" "${app_args[@]}"
if [[ "$install_voice" == true ]]; then
  bash "$root/sunay-voice/scripts/install.sh" --profile "$profile"
fi
