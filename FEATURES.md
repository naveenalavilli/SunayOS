# Sunay OS features

Sunay OS is an Ubuntu-based desktop with offline voice controls and a shared local AI engine. Standard targets everyday PCs and Lite uses Xfce for older machines. Both editions use the base desktop's normal settings and applications.

## Available in desktop setup

| Area | Features |
| --- | --- |
| Voice and text | Keyboard shortcut or typed requests, automatic stop on silence, offline Whisper transcription and Piper replies. |
| Dictation | Record a short passage with local speech recognition, review it, and copy it for pasting into another app. |
| Desktop controls | Change dark mode, text size, volume and Wi-Fi state with a preview and undo. Open installed apps. Check sound output, Wi-Fi status and free disk space. |
| Explain copied text | Ask for a plain-language explanation of copied text from the assistant card. It uses a loopback model endpoint and has no desktop tool access. |
| Active window | Request an explanation of accessible text in the active window through the local model. |
| Semantic search | Rank text files in a chosen folder with a separately configured local embedding server. |
| Recovery and onboarding | Snapshot and restore Sunay configuration. Preview edition and app choices in guided terminal setup. |
| Local AI | llama.cpp user service with memory-tiered Qwen 3.5 models. OpenAI-compatible and Ollama-compatible local endpoints. Pinned engine and model revisions, with checksum verification for Qwen and Whisper downloads. |
| Privacy | Local GTK dashboard for recent microphone and assistant activity, with per-account AI pause and resume. Detailed logs are opt-in. |
| Everyday apps | Thunderbird on Standard, Geary on Lite. Notepad Next, Firewall Settings, Git and GitHub CLI on both. |
| Browser | Nabsun amd64 Debian package. Ubuntu CI verified package installation and default HTTP/HTTPS registration. New profiles target the shared local model. |
| Editors | VSCodium on Standard and in the Lite developer bundle. Setup accepts Microsoft's official VS Code Debian package. |
| Coding connections | Per-user install, native sign-in, status checks, and interactive project sessions for Claude Code and Codex CLI. |
| Developer bundle | Wireshark, Nmap, mitmproxy, Podman, Distrobox, zsh, fish, SQLite, PostgreSQL and Redis clients, DBeaver Community and Bruno. Standard also offers GNOME Boxes and virt-manager. |
| MacBook Air | Setup detects MacBookAir6,1 and MacBookAir6,2 and selects fan control and the Broadcom Wi-Fi driver where applicable. FaceTime HD camera detection is included. |

## Development images

The amd64 development images use the Ubuntu 26.04.1 LTS installer for Standard and Xubuntu 26.04.1 LTS for Lite. Both carry desktop setup, the developer bundle installer, Mac hardware setup and the Sunay Voice installer under `/sunay`. After installing the base desktop, mount the media and run `bash /path/to/mounted/media/sunay/setup.sh`. Setup downloads the selected apps, dependencies and models.

Both images passed SHA-256 verification, BIOS and UEFI catalog inspection, and a dry run of the embedded setup. Live boot and installation still need testing. Lite is available publicly with [download and installation instructions](https://naveenalavilli.github.io/SunayOS/#get-started). Standard can be reproduced using the [ISO build guide](iso/README.md).

## Planned and pending

- **Foundation:** FaceTime HD driver and firmware installation, in-place Ubuntu upgrades, and real-hardware verification of video, audio, Wi-Fi, Bluetooth, printing, suspend, power and accessibility with AI disabled.
- **Voice:** “Hey Sunay,” hold-to-talk, dictation across apps, and voice-guided first-run setup and migration from Windows or macOS.
- **Model options:** Gemma 4, LAN model sharing, and optional Claude, OpenAI, Gemini and OpenRouter access with consent and system-keyring storage.
- **Assistant:** Screen awareness, semantic file search, inspectable on-device memory, stronger safeguards for untrusted app content, snapshots and rollback, and a start-without-AI option.
- **Privacy:** Per-app activity attribution and cloud transfer history.
- **App integration:** Nabsun live desktop launch, link handling, and shared-model testing, voice email reading and approved replies, Notepad AI actions, and shared-model support in the editor.
- **Developer tools:** One-click VS Code, Claude Code and Codex CLI installs, local coding agents, HTTP Toolkit, ZAP, mise, terminal integration, PostgreSQL and Redis servers, and chezmoi.

See the [product plan](docs/PLAN.md) for the full design, the [release checklist](docs/RELEASE-COVERAGE.md) for validation gaps, and the [desktop setup guide](desktop/README.md) for install options.
