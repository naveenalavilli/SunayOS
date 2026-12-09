#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: bash desktop/install-apps.sh standard|lite [--developer] [--plan] [--vscode-deb FILE] [--nabsun-deb FILE]"
}

profile=${1:-}
case "$profile" in
  standard|lite) shift ;;
  -h|--help) usage; exit 0 ;;
  *) usage >&2; exit 2 ;;
esac

developer=false
plan=false
vscode_deb=
nabsun_deb=
while (( $# )); do
  case "$1" in
    --developer) developer=true; shift ;;
    --plan) plan=true; shift ;;
    --vscode-deb|--nabsun-deb)
      if [[ $# -lt 2 || "$2" != *.deb || ! -f "$2" ]]; then
        echo "$1 requires a local .deb file." >&2
        exit 2
      fi
      if [[ "$1" == --vscode-deb ]]; then
        vscode_deb=$(realpath -- "$2")
      else
        nabsun_deb=$(realpath -- "$2")
      fi
      shift 2 ;;
    *) usage >&2; exit 2 ;;
  esac
done

apt_apps=(flatpak git gh gufw)
flatpak_apps=(com.github.dail8859.NotepadNext)
if [[ "$profile" == standard ]]; then
  apt_apps+=(thunderbird)
else
  apt_apps+=(geary)
fi
if [[ "$profile" == standard || "$developer" == true ]]; then
  flatpak_apps+=(com.vscodium.codium)
fi
if [[ "$developer" == true ]]; then
  apt_apps+=(wireshark nmap mitmproxy podman distrobox zsh fish sqlite3 postgresql-client redis-tools)
  flatpak_apps+=(com.usebruno.Bruno io.dbeaver.DBeaverCommunity)
  if [[ "$profile" == standard ]]; then
    apt_apps+=(gnome-boxes virt-manager)
  fi
fi

if [[ "$plan" == true ]]; then
  printf 'Edition: %s\n' "$profile"
  printf 'APT: %s\n' "${apt_apps[*]}"
  printf 'Flathub: %s\n' "${flatpak_apps[*]}"
  [[ -z "$vscode_deb" ]] || printf 'Microsoft VS Code package: %s\n' "$vscode_deb"
  [[ -z "$nabsun_deb" ]] || printf 'Nabsun package: %s\n' "$nabsun_deb"
  exit 0
fi

if (( EUID == 0 )); then
  echo "Run from your desktop account. This installer invokes sudo for system packages." >&2
  exit 1
fi

if [[ -n "$vscode_deb" && "$(dpkg-deb -f "$vscode_deb" Package)" != code ]]; then
  echo "Expected the official Microsoft VS Code package (code)." >&2
  exit 2
fi
if [[ -n "$nabsun_deb" && "$(dpkg-deb -f "$nabsun_deb" Package)" != nabsun ]]; then
  echo "Expected a Nabsun package (nabsun)." >&2
  exit 2
fi

sudo apt-get update
if [[ "$developer" == true ]]; then
  # Keep capture privileges restricted to administrators on fresh installs.
  if ! dpkg-query -W -f='${Status}' wireshark-common 2>/dev/null | grep -qx 'install ok installed'; then
    printf '%s\n' 'wireshark-common wireshark-common/install-setuid boolean false' |
      sudo debconf-set-selections
  fi
fi
sudo apt-get install -y "${apt_apps[@]}"
flatpak remote-add --user --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
flatpak install --user -y flathub "${flatpak_apps[@]}"

if [[ -n "$vscode_deb" ]]; then
  sudo apt-get install -- "$vscode_deb"
fi
if [[ -n "$nabsun_deb" ]]; then
  sudo apt-get install -- "$nabsun_deb"
  desktop=$(dpkg-query -L nabsun | awk '/^\/usr\/share\/applications\/nabsun\.desktop$/ {print "nabsun.desktop"}')
  if [[ -z "$desktop" ]]; then
    echo "Nabsun installed, but its browser launcher was not found." >&2
    exit 1
  fi
  xdg-settings set default-web-browser "$desktop"
fi
