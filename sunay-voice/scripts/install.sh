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
elif (( RAM_GB < 14 )); then
  LLM_REPO="unsloth/Qwen3.5-2B-GGUF"; LLM_CTX=4096; STT_THREADS=4
else
  LLM_REPO="unsloth/Qwen3.5-4B-GGUF"; LLM_CTX=4096; STT_THREADS=4
fi
LLM_QUANT="${SUNAY_LLM_QUANT:-Q4_K_M}"
WHISPER_MODEL="${SUNAY_WHISPER_MODEL:-base.en}"   # GUESS for both profiles; tiny.en is faster, less accurate
say "Profile: $PROFILE (${RAM_GB} GB RAM), model: $LLM_REPO ($LLM_QUANT), speech: whisper $WHISPER_MODEL"

# ---------- system packages ----------
if (( DO_APT )); then
  say "Installing system packages (needs your password)"
  sudo apt-get update
  sudo apt-get install -y build-essential cmake git curl ca-certificates libcurl4-openssl-dev \
    python3 python3-venv python3-gi gir1.2-gtk-3.0 \
    alsa-utils wireplumber network-manager libglib2.0-bin
fi

# ---------- engines ----------
build() {  # build <name> <git url> <targets...>
  local name="$1" url="$2"; shift 2
  if [[ -d "$SRC/$name/.git" ]]; then git -C "$SRC/$name" pull --ff-only
  else git clone --depth 1 "$url" "$SRC/$name"; fi
  # Static binaries, tuned for this CPU (GGML_NATIVE). Build on each machine; don't copy between them.
  cmake -S "$SRC/$name" -B "$SRC/$name/build" -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF \
        -DGGML_NATIVE=ON "${CMAKE_EXTRA[@]}"
  cmake --build "$SRC/$name/build" --config Release -j "$(nproc)" --target "$@"
  for t in "$@"; do install -m 755 "$SRC/$name/build/bin/$t" "$BIN/$t"; done
}
if (( DO_BUILD )); then
  say "Building llama.cpp (local model engine). On a 2013 MacBook Air this takes a while."
  CMAKE_EXTRA=(-DLLAMA_BUILD_TESTS=OFF) build llama.cpp https://github.com/ggml-org/llama.cpp llama-server
  say "Building whisper.cpp (speech recognition)"
  CMAKE_EXTRA=() build whisper.cpp https://github.com/ggml-org/whisper.cpp whisper-cli whisper-server
fi

# ---------- assistant ----------
say "Installing the assistant and Piper voice into $DATA/venv"
python3 -m venv --system-site-packages "$DATA/venv"   # system site packages = the distro's GTK bindings
"$DATA/venv/bin/pip" install --upgrade --quiet pip
"$DATA/venv/bin/pip" install --upgrade --quiet "$HERE[tts]"
mkdir -p "$HOME/.local/bin"
ln -sf "$DATA/venv/bin/sunay-voice" "$HOME/.local/bin/sunay-voice"

# ---------- models ----------
if (( DO_MODELS )); then
  say "Downloading speech model ggml-$WHISPER_MODEL.bin"
  [[ -f "$MODELS/ggml-$WHISPER_MODEL.bin" ]] || curl -fL --progress-bar -o "$MODELS/ggml-$WHISPER_MODEL.bin" \
    "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-$WHISPER_MODEL.bin"

  say "Finding the $LLM_QUANT file in $LLM_REPO"
  LLM_FILE=$(curl -fsSL "https://huggingface.co/api/models/$LLM_REPO" | python3 -c '
import json, sys
quant = sys.argv[1].lower()
files = [s["rfilename"] for s in json.load(sys.stdin)["siblings"]]
hits = [f for f in files if f.lower().endswith(".gguf") and quant in f.lower() and "mmproj" not in f.lower()]
print(sorted(hits, key=len)[0] if hits else "")' "$LLM_QUANT")
  if [[ -z "$LLM_FILE" ]]; then echo "No $LLM_QUANT GGUF found in $LLM_REPO"; exit 1; fi
  [[ -f "$MODELS/$LLM_FILE" ]] || curl -fL --progress-bar -o "$MODELS/$LLM_FILE" \
    "https://huggingface.co/$LLM_REPO/resolve/main/$LLM_FILE"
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
  systemctl --user enable --now sunay-llm sunay-stt
  if ss -ltn 2>/dev/null | grep -q ':11434 '; then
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

say "Done. Check everything with: sunay-voice doctor"
echo "Then press Ctrl+Alt+V and say: turn on dark mode"
