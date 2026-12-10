# Sunay desktop apps

From the repository root, run the desktop setup on an installed Ubuntu or Xubuntu system.

```sh
bash desktop/setup.sh standard --plan
bash desktop/setup.sh standard --developer
bash desktop/setup.sh lite --without-voice
```

Setup installs the selected desktop apps, then installs the local voice assistant unless you pass `--without-voice`. It accepts the same developer and local package options as the apps installer. Use `--plan` to preview the selection before installing.

Setup detects the MacBook Air 6,1 and 6,2 models and selects `mbpfan`. If the BCM4360 Wi-Fi device is present, setup also selects Broadcom STA DKMS and headers for the running kernel. Use Ethernet or USB tethering if Wi-Fi is unavailable before setup. FaceTime HD detection is present and its driver and firmware installation is pending. This profile still needs testing on the reference MacBook Air.

Use the desktop bundle on Ubuntu or Xubuntu independently of Sunay Voice.

```sh
bash desktop/install-apps.sh standard --plan
bash desktop/install-apps.sh standard --developer
bash desktop/install-apps.sh lite
```

Both editions use Ubuntu packages for Git, GitHub CLI and the firewall settings app, and Flathub for Notepad Next. Standard adds Thunderbird and VSCodium. Lite adds Geary and includes VSCodium when the developer bundle is selected.

The developer bundle adds Wireshark, Nmap, mitmproxy, Podman, Distrobox, zsh, fish, SQLite, PostgreSQL and Redis command-line clients, Bruno, and DBeaver Community. Standard also adds GNOME Boxes and virt-manager. Database servers are still pending. New Wireshark installs keep capture restricted to administrators.

Pass `--vscode-deb /path/to/code.deb` to install the official Microsoft VS Code package downloaded from Microsoft. The **Build Nabsun for Sunay** workflow builds an amd64 Debian package from a pinned Nabsun revision. Pass that artifact to setup with `--nabsun-deb /path/to/nabsun.deb` to install it and set it as the current user's default browser. The build uses the Sunay Ollama-compatible endpoint at `http://127.0.0.1:11434` and defaults to Qwen 3.5 for new profiles. Existing Nabsun profiles keep their saved settings.

### Coding connections

Run `sunay-voice coding` and select **Install** for Claude Code or Codex CLI. This requires Node.js 22 or newer and npm, and installs the provider's npm package into Sunay's per-user data directory. You can also install [Claude Code](https://code.claude.com/docs/en/setup) or [Codex CLI](https://developers.openai.com/codex/cli) separately. The connection window can start native sign-in, check sign-in status, and open an interactive terminal in a project folder. The provider CLI handles credentials and session permissions.

```sh
sunay-voice coding status
sunay-voice coding install codex
sunay-voice coding connect claude
sunay-voice coding connect codex
sunay-voice coding open codex /path/to/project
sunay-voice coding open claude /path/to/project --resume SESSION_ID
```

Choose a project folder you trust. Each CLI follows its own settings, permissions, and account plan. Sunay opens the terminal session without transferring clipboard contents, project files, or prompts.
