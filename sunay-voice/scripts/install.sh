#!/usr/bin/env bash
# Sunay OS voice prototype installer for stock Ubuntu 26.04 (GNOME) or Xubuntu (Xfce).
# Builds llama.cpp and whisper.cpp from source for THIS machine's CPU, downloads the models,
# installs the assistant into its own Python environment and sets up services + the talk key.
#
# Usage: scripts/install.sh [--profile lite|standard|auto] [--no-apt] [--skip-build] [--skip-models]
# Run it as your normal user (it calls sudo only for apt). Safe to run again to update.
set -euo pipefail

PROFILE=auto; DO_APT=1; DO_BUILD=1; DO_MODELS=1
while [[ $# -gt 0 ]]; do
  case "$1" in
    --profile) PROFILE="$2"; shift ;;
    --no-apt) DO_APT=0 ;;
    --skip-build) DO_BUILD=0 ;;
    --skip-models) DO_MODELS=0 ;;
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    *) echo "Unknown option $1"; exit 2 ;;
  esac
  shift
done

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}/sunay-voice"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}/sunay-voice"
BIN="$DATA/bin"; MODELS="$DATA/models"; SRC="$DATA/src"
mkdir -p "$BIN" "$MODELS" "$SRC" "$CONF" "$DATA/voices"
say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

# ---------- profile ----------
RAM_GB=$(awk '/MemTotal/ {printf "%d", $2/1024/1024 + 0.5}' /proc/meminfo)
if [[ "$PROFILE" == auto ]]; then
  if (( RAM_GB <= 6 )); then PROFILE=lite; else PROFILE=standard; fi
fi
# Model choice from the plan: Qwen 3.5 0.8B on 4 GB, 2B on 8 GB, 4B on 16 GB+. (Quant Q4_K_M is a GUESS.)
if [[ "$PROFILE" == lite ]]; then
  LLM_REPO="unsloth/Qwen3.5-0.8B-GGUF"; LLM_CTX=2048; STT_THREADS=2
  LLM_REV=6ab461498e2023f6e3c1baea90a8f0fe38ab64d0
elif (( RAM_GB < 14 )); then
  LLM_REPO="unsloth/Qwen3.5-2B-GGUF"; LLM_CTX=4096; STT_THREADS=4
  LLM_REV=f6d5376be1edb4d416d56da11e5397a961aca8ae
else
  LLM_REPO="unsloth/Qwen3.5-4B-GGUF"; LLM_CTX=4096; STT_THREADS=4
  LLM_REV=e87f176479d0855a907a41277aca2f8ee7a09523
fi
LLM_QUANT="${SUNAY_LLM_QUANT:-Q4_K_M}"
WHISPER_MODEL="${SUNAY_WHISPER_MODEL:-base.en}"   # GUESS for both profiles; tiny.en is faster, less accurate
say "Profile: $PROFILE (${RAM_GB} GB RAM), model: $LLM_REPO ($LLM_QUANT), speech: whisper $WHISPER_MODEL"

# ---------- system packages ----------
if (( DO_APT )); then
  say "Installing system packages (needs your password)"
  sudo apt-get update
  sudo apt-get install -y build-essential cmake git curl ca-certificates libcurl4-openssl-dev \
    python3 python3-venv python3-gi gir1.2-gtk-3.0 gir1.2-atspi-2.0 \
    alsa-utils wireplumber network-manager libglib2.0-bin
fi

# ---------- engines ----------
build() {  # build <name> <git url> <revision> <targets...>
  local name="$1" url="$2" revision="$3"; shift 3
  local checkout="$SRC/$name-$revision"
  if [[ ! -d "$checkout/.git" ]]; then git init -q "$checkout"; fi
  if [[ "$(git -C "$checkout" rev-parse --verify HEAD 2>/dev/null || true)" != "$revision" ]]; then
    git -C "$checkout" fetch --depth 1 "$url" "$revision"
    git -C "$checkout" checkout --detach "$revision"
  fi
  # Static binaries, tuned for this CPU (GGML_NATIVE). Build on each machine; don't copy between them.
  cmake -S "$checkout" -B "$checkout/build" -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF \
        -DGGML_NATIVE=ON "${CMAKE_EXTRA[@]}"
  cmake --build "$checkout/build" --config Release -j "$(nproc)" --target "$@"
  for t in "$@"; do install -m 755 "$checkout/build/bin/$t" "$BIN/$t"; done
}
if (( DO_BUILD )); then
  say "Building llama.cpp (local model engine). On a 2013 MacBook Air this takes a while."
  CMAKE_EXTRA=(-DLLAMA_BUILD_TESTS=OFF)
  build llama.cpp https://github.com/ggml-org/llama.cpp 279ba5e94eafd82b0ef120dcfae8ba09af4ddc12 llama-server
  say "Building whisper.cpp (speech recognition)"
  CMAKE_EXTRA=()
  build whisper.cpp https://github.com/ggml-org/whisper.cpp 45acbbae461c975622bdb6093176b6ddabd1b9ff whisper-cli whisper-server
fi

# ---------- assistant ----------
say "Installing the assistant and Piper voice into $DATA/venv"
python3 -m venv --system-site-packages "$DATA/venv"   # system site packages = the distro's GTK bindings
"$DATA/venv/bin/pip" install --upgrade --quiet pip
"$DATA/venv/bin/pip" install --upgrade --quiet "$HERE[tts]"
mkdir -p "$HOME/.local/bin"
ln -sf "$DATA/venv/bin/sunay-voice" "$HOME/.local/bin/sunay-voice"

# ---------- models ----------
download_model() {
  local dest=$1 url=$2 digest=$3 partial
  if [[ -f "$dest" ]] && printf '%s  %s\n' "$digest" "$dest" | sha256sum --check --status; then
    return 0
  fi
  partial=$(mktemp -- "$dest.part.XXXXXXXX")
  if curl -fL --progress-bar -o "$partial" "$url" &&
     printf '%s  %s\n' "$digest" "$partial" | sha256sum --check --status &&
     mv -f -- "$partial" "$dest"; then
    return 0
  fi
  rm -f -- "$partial"
  echo "Could not download or verify $dest" >&2
  return 1
}

model_file() {
  local repo=$1 revision=$2 wanted=$3
  curl -fsSL "https://huggingface.co/api/models/$repo/revision/$revision?blobs=true" |
    python3 -c '
import json, sys
name = sys.argv[1]
for item in json.load(sys.stdin)["siblings"]:
    if item["rfilename"].casefold() == name.casefold():
        digest = item.get("lfs", {}).get("sha256", "")
        if len(digest) == 64 and all(c in "0123456789abcdef" for c in digest):
            print(digest)
            break
else:
    sys.exit(f"No checksum found for {name} at the pinned model revision.")
' "$wanted"
}

if (( DO_MODELS )); then
  WHISPER_REPO=ggerganov/whisper.cpp
  WHISPER_REV=5359861c739e955e79d9a303bcbc70fb988958b1
  WHISPER_FILE="ggml-$WHISPER_MODEL.bin"
  say "Checking speech model $WHISPER_FILE"
  WHISPER_SHA=$(model_file "$WHISPER_REPO" "$WHISPER_REV" "$WHISPER_FILE")
  download_model "$MODELS/$WHISPER_FILE" \
    "https://huggingface.co/$WHISPER_REPO/resolve/$WHISPER_REV/$WHISPER_FILE" "$WHISPER_SHA"

  LLM_FILE="${LLM_REPO##*/}"
  LLM_FILE="${LLM_FILE%-GGUF}-$LLM_QUANT.gguf"
  say "Checking language model $LLM_FILE"
  LLM_SHA=$(model_file "$LLM_REPO" "$LLM_REV" "$LLM_FILE")
  download_model "$MODELS/$LLM_FILE" \
    "https://huggingface.co/$LLM_REPO/resolve/$LLM_REV/$LLM_FILE" "$LLM_SHA"
  ln -sf "$MODELS/$LLM_FILE" "$MODELS/llm.gguf"

  say "Downloading the Piper voice"
  "$DATA/venv/bin/python" -m piper_tts.download_voices en_US-lessac-medium --data-dir "$DATA/voices"
fi

# ---------- settings ----------
cat > "$CONF/engine.env" <<ENV
SUNAY_LLM_MODEL=$MODELS/llm.gguf
SUNAY_LLM_ALIAS=qwen3.5
SUNAY_LLM_CTX=$LLM_CTX
SUNAY_STT_MODEL=$MODELS/ggml-$WHISPER_MODEL.bin
SUNAY_STT_THREADS=$STT_THREADS
ENV
if [[ ! -f "$CONF/config.toml" ]]; then
  cat > "$CONF/config.toml" <<TOML
# Your settings. Anything here overrides sunay_voice/default.toml.
profile = "$PROFILE"

[stt]
model = "$MODELS/ggml-$WHISPER_MODEL.bin"
TOML
fi

# ---------- services ----------
say "Setting up background services"
mkdir -p "${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user" "${XDG_CONFIG_HOME:-$HOME/.config}/autostart"
cp "$HERE"/services/sunay-{llm,stt,gateway}.service "${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/"
cp "$HERE/services/sunay-voice.desktop" "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/"
if systemctl --user show-environment >/dev/null 2>&1; then
  systemctl --user daemon-reload
  systemctl --user enable sunay-llm sunay-stt
  systemctl --user restart sunay-llm sunay-stt
  if systemctl --user is-active --quiet sunay-gateway; then
    systemctl --user restart sunay-gateway
  elif ss -ltn 2>/dev/null | grep -q ':11434 '; then
    echo "Port 11434 is taken (Ollama installed?), so the Ollama-compatible gateway stays off."
  else
    systemctl --user enable --now sunay-gateway
  fi
else
  echo "No systemd user session here; start the engines by hand (see README)."
fi

if [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
  "$DATA/venv/bin/sunay-voice" shortcut || true
  nohup "$DATA/venv/bin/sunay-voice" daemon >/dev/null 2>&1 &
fi

say "Done. Check everything with: $(printf '%q' "$DATA/venv/bin/sunay-voice") doctor"
echo "Then press Ctrl+Alt+V and say: turn on dark mode"
