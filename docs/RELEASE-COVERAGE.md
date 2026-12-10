# Sunay OS release coverage

Use the product plan and the user's feature list as release scope. An install path or source build still needs validation on the target desktop before release.

For user-visible changes, update [FEATURES.md](../FEATURES.md) and the [product site](../website/index.html) with the same verification status. GitHub Pages publishes site changes pushed to `main`.

| Area | Available in the repository | Open before completion |
| --- | --- | --- |
| Foundation | Standard and Lite setup for Ubuntu and Xubuntu. MacBook Air detection and Wi-Fi and fan package selection. | Validate on the 2013 MacBook Air and complete FaceTime HD. Verify video, audio, Wi-Fi, Bluetooth, printing, suspend, power, and accessibility with AI disabled. Verify normal controls for each AI feature and in-place Ubuntu upgrades. |
| Voice | Keyboard shortcut, silence stop, offline Whisper and Piper pipeline, and 70 model-routing evaluation cases. | Wake word, true hold-to-talk, dictation across the desktop, real voice and latency tests for both editions, and confirmation-card focus on GNOME Wayland. |
| Shared AI | llama.cpp user service, hardware-tiered Qwen 3.5 installer, OpenAI-compatible inference and Ollama-compatible gateway. Engine and model revisions are pinned, and Qwen and Whisper downloads are verified against SHA-256 digests. | Full installation test on Ubuntu and Xubuntu, Gemma 4 selection, Claude/OpenAI/Gemini/OpenRouter routing and consent, system-keyring accounts UI, LAN model setup, and app-by-app shared inference validation. |
| Assistant and safety | Setting previews and undo, app launching, basic read-only diagnostics, metadata activity log, local privacy window. | Full action policy for browser, file and email content, snapshots and rollback, start without AI, inspectable local memory, screen awareness, semantic file search, cloud transfer and app attribution, and voice-guided setup and migration. |
| Desktop apps | Nabsun amd64 Debian package installs and registers as the default HTTP/HTTPS handler on the Ubuntu CI runner. Thunderbird or Geary, Notepad Next, Firewall Settings, Git and GitHub CLI. | Verify Nabsun launches and opens links on GNOME and Xfce, and uses shared inference. Implement voice reading and approved replies in email. Validate app launches in both editions. |
| Editor and coding | VSCodium selection, official VS Code local package installer, and per-user Claude Code and Codex CLI installation, connection and project launch. | One-click VS Code install, live account verification, approved coding-task handoff, editor connection to shared inference, and local coding-agent integration. |
| Developer and security | Wireshark, mitmproxy, Nmap, Podman, Distrobox, zsh, fish, SQLite, PostgreSQL and Redis clients, DBeaver, Bruno, and Standard VM tools. | HTTP Toolkit, ZAP, mise, PostgreSQL and Redis servers, chezmoi, terminal integration, and package and launch checks. |

The Standard and Lite development ISOs passed checksum, BIOS and UEFI boot catalog, and embedded setup checks. Live boot, installation, and production release images remain pending.

## Implementation checkpoints

- [x] Add a per-account AI pause and resume command with a persistent startup guard.
- [x] Expose pause and resume in the privacy dashboard.
- [ ] Verify that pausing stops the assistant and model endpoints on both editions, including after signing out and back in.
- [ ] Verify normal desktop controls on both editions with Sunay AI paused.
- [x] Build an amd64 Nabsun Debian package in [GitHub Actions](https://github.com/naveenalavilli/SunayOS/actions/runs/48424742449) and inspect its package identity and launcher.
- [x] Install the Nabsun package and verify default HTTP and HTTPS associations in [Ubuntu CI](https://github.com/naveenalavilli/SunayOS/actions/runs/48430072862).
- [ ] Verify Nabsun launches and opens links on GNOME and Xfce, and uses the shared Sunay model.
- [ ] Test voice and settings on GNOME Wayland and Xfce. Then verify wake word, hold-to-talk, and dictation.
- [x] Add local dictation with transcript preview and an explicit copy action.
- [ ] Verify dictation with a real microphone and paste into apps on GNOME and Xfce.
- [ ] Verify credential storage, provider routing, cloud consent and auditing, and LAN model sharing.
- [ ] Verify screen explanation, semantic search, personal memory, and safeguards for untrusted content.
- [x] Add explicit clipboard explanations with local-only transport and no desktop tool access.
- [x] Add explicit AT-SPI window explanation with password and editable fields skipped.
- [x] Add semantic search of local text files via a loopback embedding server.
- [x] Add Sunay configuration snapshot and restore, and guided terminal setup.
- [ ] Verify clipboard and focused-window explanation on GNOME and Xfce, and evaluate search using a real embedding model.
- [ ] Add a bundled embedding model and background index, system rollback, and voice-guided onboarding with migration.
- [ ] Verify snapshot rollback, recovery startup, guided setup, and migration.
- [ ] Verify mail, editor, notepad, and developer integrations on the applicable editions.
- [x] Add Claude Code and Codex CLI status, native sign-in launch, and interactive project sessions.
- [x] Add per-user Claude Code and Codex CLI installation from Coding Connections. [Ubuntu CI](https://github.com/naveenalavilli/SunayOS/actions/runs/48472176849) installed both packages and ran their version commands.
- [ ] Verify provider sign-in and terminal launch on both editions with real accounts.
- [ ] Verify Mac drivers, standard desktop devices, and in-place upgrades.
- [x] Verify the [release dry run](https://github.com/naveenalavilli/SunayOS/actions/runs/48430991517), including GTK startup, setup and ISO fixture tests, Nabsun installation, and checksummed release assets.
- [x] Validate the [first version-tagged draft](https://github.com/naveenalavilli/SunayOS/actions/runs/48431984410) and download and verify the attached release assets.
- [x] Publish the verified Lite development ISO as three parts in the [preview release](https://github.com/naveenalavilli/SunayOS/releases/tag/v0.1.0-preview.1), with join and install instructions on the [product site](https://naveenalavilli.github.io/SunayOS/#get-started).
- [x] Assemble Standard development media from Ubuntu 26.04.1 amd64 and verify the checksum, BIOS and UEFI entries, and embedded Standard setup plan.
- [ ] Build both release images and test boot, installation, and first run before publishing.
