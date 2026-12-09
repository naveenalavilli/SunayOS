# Sunay OS: plan v1

Dec 9, 2026 · Naveen

> Exported from the living plan doc on 2026-12-09: https://claude.ai/artifact/KhVtLKxB1qcFx7TLQHk4xd. That doc is where the plan is discussed and edited; this copy is updated in the repo when the plan changes.
>
> Build status: the first prototype is in [`sunay-voice/`](../sunay-voice/). Decisions made while building it: the assistant card uses GTK 3 (not GTK 4) so the Xfce Lite edition shares libraries already in memory on 4 GB machines; listening starts on a key press and stops by itself on silence (true hold-to-talk later); opening an app runs without asking.

Sunay OS is a voice-first, AI-native edition of Ubuntu 26.04 LTS for everyday, non-technical people. A small AI model runs on the computer itself, so it works offline and privately; a cloud model is optional. The first step is a six-week prototype: hold a key, speak a request like "make the text bigger", approve it, and it happens.

## Open questions for Naveen

- [ ] Which languages must voice support first (English only, or others from day one)?
- [ ] Should v1 include an optional cloud model, or stay fully local?
- [ ] Is Ubuntu (with snaps) fine, or should we base it on Debian 13 instead?
- [ ] What are the specs of the newer computer you will build on (RAM, CPU, any GPU)?
- [ ] Is this a solo project for now, and how many hours a week can go into it?

## Who it is for and what "AI-native" means

The OS is for everyone, so the AI has to replace jargon, not add to it. A person who has never opened a terminal should be able to say what they want and have the computer do it, safely, with a clear undo.

For an everyday user, "AI-native" means four things:

- **Ask, don't hunt.** Voice is a first-class way in: say a wake word or hold one key and speak, or type if you prefer. "Make the text bigger", "connect to my phone's hotspot", "why is my laptop slow?" just work.
- **The computer explains itself.** Error messages, update prompts and settings come with a plain-language "what does this mean?" button.
- **Find anything by meaning.** "The PDF about my electricity bill from last spring" finds the file without knowing its name or folder.
- **Private by default.** A small model runs on the machine itself, so it works offline and nothing leaves the computer unless the user turns on a cloud model.

What it is not, at least in v1: an AI that silently runs the computer. Every action that changes something is shown first and can be undone.

## Baseline: everything a normal Linux desktop does

Every basic feature of the base distro is always present and always works, with or without AI. The AI is a layer on top: it can switch on Bluetooth for you, but the Bluetooth switch is still in Settings and still works if the AI service is off, crashed, or uninstalled.

| Area | Always included | Standard Ubuntu component |
| --- | --- | --- |
| Display and video | Graphics drivers, external monitors, brightness, night light, video playback with common codecs | Mesa / vendor drivers, GStreamer, multimedia codecs |
| Audio | Speakers, headphones, microphones, Bluetooth audio, volume keys | PipeWire |
| Networking | Wi-Fi, Ethernet, mobile hotspot, VPN | NetworkManager |
| Bluetooth | Pairing, headsets, mice, keyboards, file transfer | BlueZ |
| Devices | USB drives, printers and scanners, webcams, touchpads | udev, CUPS, SANE, libinput |
| Power | Battery status, suspend, power profiles, lid close | systemd-logind, power-profiles-daemon |
| Input and language | Keyboard layouts, input methods for non-Latin scripts | IBus |
| Accessibility | Screen reader, zoom, high contrast, on-screen keyboard | Orca and desktop settings |
| Files and apps | File manager, app store, system updates | Nautilus or Thunar, apt and snap |
| Security | Firewall, disk encryption, user accounts, lock screen | ufw, LUKS, polkit |

Rules that keep this true:

1. **Never remove or replace.** We add packages to Ubuntu; we do not remove its core desktop, settings app or drivers.
2. **Every AI action has a normal button.** Anything the assistant can do must also be doable from Settings or the menus.
3. **AI-off test before every release.** Each ISO is tested with the AI service disabled; video, audio, Wi-Fi, Bluetooth, printing and suspend must all pass.
4. **The AI service can't take the system down.** It runs as a separate, memory-limited service; if it crashes or runs out of memory, the desktop keeps running and the service restarts quietly.

## Required features

Voice is a first-class input: every feature below works by speaking as well as typing, and the computer can answer out loud. Typing stays available everywhere, for quiet places and for people who prefer it.

### Voice

| Requirement | What the user experiences | Likely building block |
| --- | --- | --- |
| Two ways to start talking | Say a wake word ("Hey Sunay"), or hold one key and speak | openWakeWord-style detector on the device; push-to-talk works even when wake word is off |
| Offline speech-to-text | Works without internet, words appear as you speak | whisper.cpp or Parakeet, the same engines Ubuntu's own Myna dictation uses ([It's FOSS, Nov 2026](https://itsfoss.com/newsletter/local-ai-weekly-10/)); small English model on weak laptops |
| Spoken replies | The assistant reads answers aloud; can be turned off | Piper, an offline text-to-speech engine |
| Dictation anywhere | Speak into any text box: email, documents, browser | Types the transcript into the focused window |
| Talk to any app (later) | "Open Firefox", "scroll down", "click Send" | The Linux accessibility tree (AT-SPI), which screen readers already use |
| Visible privacy | A mic icon is always shown while listening; audio is never saved or sent out unless the user turns cloud on | Wake word and speech-to-text run on the device |

**Guess:** the voice pieces add roughly 0.5 to 1 GB of RAM on top of the language model, so on 4 GB machines the wake word may need to be off by default, leaving push-to-talk.

### The v1 feature list

| # | Feature | Example the user says | How it works |
| --- | --- | --- | --- |
| 1 | Voice and text assistant | "Hey Sunay, what's using my battery?" | Assistant window or voice-only mode, talking to the local AI service |
| 2 | Settings by asking | "Make the text bigger", "connect to Home Wi-Fi" | The model picks a vetted tool, shows the change, applies it, offers undo |
| 3 | Dictation anywhere | "New paragraph. Dear Priya, thanks for..." | Speech-to-text typed into the focused app |
| 4 | Explain this | "What does this error mean?" | The on-screen text is sent to the model with a plain-words prompt |
| 5 | Find by meaning | "Find the PDF about my electricity bill" | Background index of Documents, Downloads and Desktop |
| 6 | Fix my computer | "My sound stopped working" | Read-only diagnostics summarised, fixes offered for approval |
| 7 | Safety controls | "Undo that", "turn off AI" | Preview before changes, action log, one switch to disable all AI |

Later: voice control of any app, installing apps by asking, summaries of documents and web pages, and a natural-language terminal for power users.

### More v1 features and what comes next

A review against what an AI OS needs found twelve more features. The six marked v1 are confirmed for v1, alongside the seven above, because they affect safety, trust or first impressions. The rest are on the roadmap after v1.

| Priority | Feature | Why it matters | Sketch |
| --- | --- | --- | --- |
| v1 | Protection from hidden instructions | A web page, email or file can contain text that tries to trick the AI ("delete the user's files"). With Nabsun and file search feeding the AI, this is the biggest risk | Content the AI reads can never trigger an action by itself; every change still needs the user's yes; a stricter mode for anything from the web |
| v1 | Snapshots and recovery | An AI-made change or update could break something | Automatic system snapshot before updates and risky actions (Timeshift); "Go back to yesterday" by voice or button; boot option "Start without AI" |
| v1 | Personal memory you control | The assistant should remember "my printer is the HP one" or "I like large text" | Stored only on the device, encrypted; "What do you know about me?" shows it all, with edit and delete |
| v1 | Privacy dashboard | People need to see what the AI and microphone did | One page: mic use, AI actions log, which apps use the AI, what went to the cloud; zero telemetry by default |
| v1 | Screen awareness | "What does this mean?" or "reply to this" needs to know what's on screen | Reads the focused window through the accessibility tree, only when asked, with a visible indicator |
| v1 | Guided first-run setup | Non-technical users need a gentle start | Set up by voice: language, Wi-Fi, privacy choices, model download, a two-minute tour; import files and bookmarks from Windows or macOS |
| Next | Multilingual voice and UI | "For everyone" means more than English | Whisper-family models cover many languages; pick the first languages to support |
| Next | AI for accessibility | Huge benefit for blind and low-mobility users | Describe the screen and images aloud; full voice control of apps |
| Next | Routines | "Every Friday back up my photos" | Scheduled and triggered tasks the user creates by voice, shown in a list |
| Next | App SDK | Other apps should plug into the assistant | Apps register their own MCP tools; one permission model for all |
| Next | Safe model updates | Models change every few months | Signed model downloads, quality checks before release, roll back to the previous model |
| Later | Phone link, accounts, family controls | Everyday convenience and safety | Phone notifications and files (GSConnect / KDE Connect), calendar assistant, parental controls |

### Local and cloud models

The default is **local first, cloud optional**. A small model runs on the machine for everyday commands, and the user can add a cloud model (Claude, GPT, Gemini) with their own account for harder questions.

- Local keeps it private, offline and free, which matters for "everyone".
- Small local models are weaker at long reasoning, so the assistant can say "this needs the cloud model" and ask before sending anything out.
- On Lite machines with too little RAM, the first-run setup recommends cloud and explains why.

**Open question:** should v1 ship a cloud option at all? It is the quickest route to a good experience on old hardware, but needs an account or API key, which is a hurdle for non-technical users.

## AI models

**Recommendation: default to the Qwen 3.5 family, with Gemma 4 as the alternative.** Both are Apache 2.0, which lets us ship and update them freely, and both support tool calling, which the assistant needs to change settings. Avoid bundling Llama models: Meta's license adds conditions that Apache-licensed models do not.

| Tier | Default model | Alternative | Notes |
| --- | --- | --- | --- |
| Lite, 4 GB (e.g. 2013 MacBook Air) | [Qwen 3.5 0.8B](https://huggingface.co/Qwen/Qwen3.5-2B) | Qwen 3 0.6B | Commands only; open chat goes to the cloud model |
| 8 GB | Qwen 3.5 2B | [Gemma 4 E2B](https://huggingface.co/google/gemma-4-E2B) | Gemma 4 E2B also understands audio and images, but is larger on disk |
| 16 GB | Qwen 3.5 4B | Gemma 4 E4B | Good everyday assistant |
| 32 GB or a GPU | Qwen 3.5 9B | Gemma 4 26B A4B | The 26B Gemma only uses about 4B per word, so it is fast for its size if RAM allows |

The OS also needs a few small helper models, all running on the same inference service:

| Job | Proposed model | License |
| --- | --- | --- |
| Speech to text | Whisper (via whisper.cpp), or Parakeet | MIT / CC-BY 4.0 |
| Text to speech | Piper voices | Varies per voice; pick permissive ones |
| Find by meaning | A small embedding model (for example Qwen3 Embedding 0.6B) | Apache 2.0 |
| Wake word | openWakeWord | Apache 2.0 |

**Guess, to confirm in the prototype:** small models are weak at choosing tools. A 2025 test found models under 4B picked the right tool only about 73% of the time, against over 90% for 8B and larger ([Docker](https://www.docker.com/blog/local-llm-tool-calling-a-practical-evaluation/)). Newer small models should do better, but this is why every action is previewed, and why the prototype's 8-of-10 gate matters.

### What the AI can be used with

- **Inside the OS:** the assistant, voice, settings, files, email, Nabsun, VS Code, command-line coding agents, git and gh, and any app that speaks the OpenAI or Ollama API on the local machine.
- **Cloud models (optional, the user's own account or key):** Anthropic Claude, OpenAI, Google Gemini, and OpenRouter (one key, many models). The inference service forwards to them, so apps never hold keys themselves.
- **The user's own server:** a more powerful PC at home running Ollama or llama.cpp can be added as a model source, so an old laptop can borrow a bigger model over the home network.

### Claude and Codex: CLIs and API keys

Claude and Codex are used two ways, and the OS supports both.

- **Through their CLIs:** Claude Code and the Codex CLI are one-click installs in the Developer bundle, kept up to date by the normal updater. They are installed from Anthropic's and OpenAI's own sources on the user's machine rather than baked into our ISO, since their licenses and fast release cycles make that the safer route. Each signs in with its own login (a subscription account) or an API key.
- **Through API keys:** an **AI accounts** page in Settings stores keys for Anthropic, OpenAI, Google and OpenRouter in the system keyring (encrypted, unlocked with the user's login), never in plain text files. The inference service reads keys from there, so the assistant, Nabsun, VS Code and other apps can use a cloud model without each holding its own copy. The CLIs can be pointed at the same stored keys.

**Assistant tie-in:** the system assistant can hand a coding task to Claude Code or Codex ("ask Claude to fix the failing test in my project"), show what it plans to change, and run it only after the user agrees. Usage and cost per provider show on the privacy dashboard.

## Base distro

**Recommendation: build on Ubuntu 26.04 LTS, and ship two editions from the same base.** The Standard edition uses a full desktop; the Lite edition uses Xfce (the Xubuntu package set) for older machines. One base means one set of packages, one updater and one AI layer to maintain.

Why Ubuntu for an OS meant for everyone: it has the widest driver and laptop support, the most beginner help online, five years of security updates from its April 2026 release, and a mature tool (Cubic) for making a custom installer. Canonical is also adding local AI pieces itself, such as "inference snaps" that package models tuned to the user's hardware ([Ubuntu Discourse, Apr 2026](https://discourse.ubuntu.com/t/the-future-of-ai-in-ubuntu/81130/1)), which we can reuse instead of building.

| Base | Good for everyday users | Older hardware | Building a custom ISO | Verdict |
| --- | --- | --- | --- | --- |
| Ubuntu 26.04 LTS | Best driver support, huge help base | Fine with Xfce (Lite edition) | Easy: Cubic, or live-build for automation | **Pick this** |
| Linux Mint | Friendliest out of the box, Windows-like | Good (Xfce edition) | Possible, but Mint's own tooling is less documented | Strong runner-up; could borrow its look |
| Debian 13 | Stable, no snaps | Very good | live-build, well documented | Good if we want to avoid snaps |
| Fedora | Modern, fast-moving | Average | Kiwi / image builder, image-based variants | Short support cycle (about 13 months) is hard for non-technical users |
| Arch | Rolling, DIY | Good | archiso, simple | Too fragile for "everyone" |
| NixOS | Reproducible, easy rollback | Good | Excellent (whole OS is one config) | Great for us, hard for users to fix; worth revisiting later |

**Guess, to confirm:** Ubuntu's snap packages are unpopular with some Linux fans. If Naveen would rather avoid them, Debian 13 is the swap, and almost nothing else in this plan changes.

**Lightweight option.** The Lite edition targets roughly 4 GB RAM machines from about 2012 onward, including old Intel Macs such as the 2013 MacBook Air (see Hardware tiers). It uses Xfce, turns off heavy background services, and defaults to a cloud model (or a very small local one) so the AI does not starve the rest of the system.

## Architecture

Everything AI goes through one background service. The screens the user sees only talk to it, and it only touches the system through a short list of vetted tools, so safety rules live in one place.

```
            One background AI service sits between the user and the system

 ┌──────────────────────┐  ┌──────────────────────┐  ┌──────────────────────────┐
 │ Voice and chat       │  │ Explain buttons      │  │ Approval prompts         │
 │ wake word, hold a    │  │ right-click any      │  │ show each change before  │
 │ key, or type         │  │ error                │  │ it runs                  │
 └──────────┬───────────┘  └──────────┬───────────┘  └────────────┬─────────────┘
            ▼                         ▼                           ▼
 ┌─────────────────────────────────────────────────────────────────────────────┐
 │ AI service (runs in the background, one per user)                           │
 │  - Sends each request to a local or cloud model, turns words into tool calls │
 │  - Permission gate: reading is automatic, changes need a yes,               │
 │    risky ones need a password                                               │
 │  - Keeps a log of every action, with one-click undo                         │
 └──────────┬─────────────────────────┬───────────────────────────┬────────────┘
            ▼                         ▼                           ▼
 ┌──────────────────────┐  ┌──────────────────────┐  ┌ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─┐
 │ Built-in inference   │  │ Tools (MCP servers)  │    Cloud models (optional)
 │ llama.cpp, one       │  │ settings, files,     │  │ Claude, GPT, Gemini      │
 │ shared API; small    │  │ Nabsun, diagnostics, │    only after the user
 │ model picked by RAM  │  │ search index         │  │ agrees                   │
 └──────────────────────┘  └──────────┬───────────┘  └ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─┘
                                      ▼
 ┌─────────────────────────────────────────────────────────────────────────────┐
 │ Ubuntu 26.04 LTS base: systemd, NetworkManager, desktop (GNOME or Xfce),    │
 │ polkit for admin rights, apt updates                                        │
 └─────────────────────────────────────────────────────────────────────────────┘
```

The model never runs raw shell commands in v1. It can only call tools we wrote, each with a fixed risk level:

- **Read** (battery level, disk space, find a file): runs straight away.
- **Change** (dark mode, Wi-Fi, volume, move files): shows a preview card, runs after the user clicks Yes, and can be undone.
- **Risky** (install or remove software, delete files, system updates): needs the admin password through polkit, the same prompt Ubuntu already uses.

Other safety rules: the service runs as the user, not root; it is confined with AppArmor; it keeps a readable log of every action; and nothing goes to a cloud model unless the user has turned cloud on. A setting turns all AI features off.

Suggested languages: Python for the service and tools (fast to build, good AI libraries), GTK 4 / libadwaita for the assistant window (fits both desktops), and D-Bus for talking to the desktop.

## Built-in inference engine

The OS ships its own inference service, installed and running from first boot, the way it ships a sound server. Every AI feature and every app (the assistant, Nabsun, third-party apps) uses this one service, so only one model sits in memory at a time. That matters most on 4 GB machines.

| Engine | Strengths | Weaknesses for us | Role |
| --- | --- | --- | --- |
| [llama.cpp](https://itsfoss.com/llama-cpp/) | Fast on plain CPUs (uses AVX2), runs any GGUF model, small, C/C++ with no Python, Vulkan for many GPUs | Lower-level: we must build model management | **Core engine** |
| [Ollama](https://machinelearningmastery.com/ollama-vs-lm-studio-vs-llama-cpp-which-local-ai-runtime-should-you-use-in-2026/) | Easy model pulls, always-on API, many apps already speak it | Its registry lags new models; another layer to ship and update | Copy its API so Ollama-ready apps work unchanged |
| vLLM | Very fast serving on big NVIDIA GPUs, many users at once | Built for servers; poor fit for CPU-only and low-RAM PCs | Optional add-on later, for workstations with a strong GPU |

**Recommended design (a guess to validate in the prototype):**

- **Engine:** llama.cpp's server, built for the CPU and GPU the installer detects.
- **One API on the machine:** an OpenAI-compatible endpoint plus Ollama-compatible routes, reachable only locally, so apps plug in without changes.
- **Model manager:** picks the default model by hardware tier, downloads and updates models like any other system update, and shows them in Settings.
- **Memory manager:** loads the model when needed and unloads it after a minute idle on low-RAM machines; answers the assistant first, apps second.
- **App access:** an app asks permission the first time it wants to use the AI (like camera or microphone access), and the user can see which apps use it.
- **Cloud routing:** the same API can forward to a cloud model when the user has turned cloud on, so apps do not need their own keys.

## Default browser: Nabsun

[Nabsun](https://github.com/naveenalavilli/nabsun) is the default browser. It is an MIT-licensed, Chromium-based browser with a built-in AI assistant that can read pages, click and fill forms with user approval, and it exposes an MCP server so outside agents can drive it. That fits this OS well: the system assistant can use Nabsun's MCP tools for anything on the web ("find the train times and fill in this form").

Three pieces of work to make it the default:

1. **Linux package.** Nabsun's repository says release packaging is not supported yet, so we need a .deb (and ideally a Flatpak) built in CI, then set it as the system default for web links.
2. **Share the OS model.** Nabsun bundles its own Qwen3 1.7B model. Inside our OS it should use the built-in inference service instead (it already supports Ollama), so the machine never holds two models. This is essential on a 4 GB Mac.
3. **Memory on old machines.** Chromium-based browsers are heavy on 4 GB. The Lite edition should tune Nabsun (tab sleeping, fewer background processes). **To test:** how Nabsun feels on the 4 GB MacBook Air.

## Built-in code editor: VS Code

**Recommendation: preinstall VSCodium, wired to the OS's built-in AI, and offer the official Microsoft VS Code as a one-click install.** Both are the same editor built from the same source; they differ in license and extension store.

|  | VSCodium (preinstalled) | Official VS Code (one-click install) |
| --- | --- | --- |
| License | MIT; we may ship it in our ISO | Microsoft's own license; we should not put it in our ISO, but the installer can add Microsoft's apt repository |
| Telemetry | Off | On by default |
| Extensions | [Open VSX](https://open-vsx.org/) store; a few Microsoft-only extensions are missing | Visual Studio Marketplace, including Copilot and Remote extensions |
| Linux packages | deb, Flatpak, snap, AppImage ([VSCodium](https://raw.githubusercontent.com/VSCodium/vscodium/HEAD/README.md)) | deb, rpm, snap |

**Tie-in with the built-in AI.** VS Code's chat can use any OpenAI-compatible server as a "Custom Endpoint" model, works fully offline with a local model, and needs no GitHub account for this ([VS Code docs](https://code.visualstudio.com/docs/agent-customization/model-providers)). We pre-configure it to point at the OS inference service, so coding help works out of the box with the same shared model. Agent mode needs a model that supports tool calling, so very small models will feel limited; cloud or a larger local model helps here. **To test:** that the same chat setup works in VSCodium; if not, the open-source Continue extension from Open VSX is the fallback.

**System assistant link.** The OS assistant can open VS Code on a folder ("open my website project"), and VS Code's agent can ask the OS assistant for system tasks, both through MCP.

**Editions.** VS Code is built on Electron and typically uses several hundred MB of RAM. The Standard edition preinstalls it. On the 4 GB Lite edition, running VS Code, Nabsun (also Chromium-based) and a model at once will run out of memory, so Lite offers it from the welcome screen instead of preinstalling it, with a note that it works best with the cloud model.

**Guess, to confirm:** since the OS is for everyone, most users will never open a code editor. A "Developer tools" checkbox in the installer (VS Code, Git, Python, terminal AI) may serve both groups better than shipping it to everyone.

### Git and GitHub CLI

**Git and the GitHub CLI (gh) are built into every edition, including Lite.** Both are small command-line tools that use almost no memory, so unlike VS Code they cost nothing on a 4 GB machine. Git comes from Ubuntu's main repository; gh (MIT license) comes from GitHub's official package repository, so it stays current rather than using Ubuntu's older copy.

- **Sign-in:** `gh auth login` opens Nabsun to sign in to GitHub; credentials are kept in the system keyring, not a plain file.
- **AI tie-in:** gh becomes an assistant tool, so the user can say "put this project on GitHub", "what changed in my repo today?" or "open an issue for this bug". Read-only requests run directly; anything that publishes (create repo, push, open an issue or pull request) shows a preview and needs the user's yes, because it is visible to others.
- **VS Code:** uses the same git and the same GitHub sign-in, so the user signs in once.

## Notepad

**Recommendation: preinstall [Notepad Next](https://ubuntuhandbook.org/index.php/2026/01/notepad-next-notepad-replication-released-0-13/), an open-source re-creation of Notepad++ for Linux, as "Notepad".** People coming from Windows will recognise it: tabs, syntax colouring, find and replace, sessions. It is a light Qt6 app shipped as a Flatpak or AppImage, so it suits the Lite edition too.

Its developers say it is stable but not yet meant for critically important work, so the desktop's own simple text editor (GNOME Text Editor on Standard, Mousepad on Lite) stays installed as the safe default for opening .txt files. The AI tie-in: "Explain" and "Rewrite" in the right-click menu, sent to the built-in AI service.

## Email

**Recommendation: Thunderbird on the Standard edition, Geary on Lite.** Thunderbird is the most complete open-source email client (several accounts, calendar, contacts, encryption). Geary is a simpler, lighter client that suits a 4 GB machine and non-technical users. Both work with Gmail, Outlook and any IMAP account. **Guess, to test:** whether Thunderbird is comfortable enough on the 4 GB MacBook Air to use one client everywhere.

Accounts are added once in Settings (online accounts), so the email client, the calendar and the assistant all share them.

**Voice and assistant:**

- "Read my new emails" or "anything important today?": a spoken summary of unread mail.
- "Reply to Priya and say I'll be there at six": the assistant drafts it, reads it back or shows it, and sends only after the user says yes. Sending is always a confirmed action, because it reaches other people.
- Dictation works in the email client like in any text box.
- "Find the email with my flight booking": searches mail by meaning, like files.

**Safety:** emails are untrusted content. Text inside an email can never make the assistant act (no "forward all your mail to..." tricks), which is exactly what the v1 hidden-instructions protection covers. Summaries of mail are done by the local model by default; mail goes to a cloud model only if the user allows it for email specifically.

**Design question:** how the assistant reads mail. Options are through the client (needs a Thunderbird add-on), or directly through the shared accounts (works with any client). The shared-accounts route is simpler and is the current lean.

## Security and network tools

These are power-user tools, so they belong in an optional **Developer and security tools** bundle (a checkbox in the installer and a button on the welcome screen), together with VS Code. Everyday users never see them unless they ask.

| Tool | Like | What it does | License | Lite edition |
| --- | --- | --- | --- | --- |
| Wireshark | Wireshark | Captures and inspects all network traffic | GPL | Fine, light enough |
| [HTTP Toolkit](https://httptoolkit.com/fiddler-alternative/) | Fiddler | Intercepts and edits HTTP(S) traffic from browsers and apps, with a friendly GUI | Open source; some features paid (Pro) | Heavy (Electron); offer, don't preinstall |
| mitmproxy | Fiddler (command line + web UI) | Scriptable HTTPS interception proxy | MIT | Fine |
| ZAP | Burp Suite | Scans your own websites for security holes | Apache 2.0 | Heavy (Java); offer, don't preinstall |
| Nmap + Zenmap |  | Finds devices and open ports on your network | Nmap's own license (free, but not a standard open-source license) | Fine |
| Firewall settings (gufw) | Windows Firewall | Simple on/off and rules for the built-in firewall | GPL | Fine; installed for everyone |

**AI tie-in:** the assistant can run read-only summaries of a capture ("what is this app talking to?", "is anything on my Wi-Fi I don't recognise?") and explain them in plain words.

**Safety rules:** capturing traffic needs the admin password the first time. HTTPS interception means trusting a special certificate, so the OS shows a clear warning, a persistent indicator while it is active, and a one-click "remove interception certificate" button. The welcome text says these tools are only for networks and devices you own or have permission to test.

**Guess, to confirm:** Fiddler itself is not open source, so HTTP Toolkit is the closest match. If you specifically need Fiddler Everywhere, it has a Linux version that users could add themselves.

## Developer bundle

The optional **Developer and security tools** bundle (installer checkbox or welcome-screen button) holds VS Code, the security tools above, and the tools below. Git and gh are outside it, built into every edition. Services such as databases and containers are installed but **not running** until first used, so they cost no memory while idle.

| Need | Proposed choice | Why | Lite edition (4 GB) |
| --- | --- | --- | --- |
| Containers | Podman with Docker-compatible commands, plus Distrobox | Rootless and daemon-free (safer, nothing running in the background); Distrobox runs other distros' tools in a container | Fine for small containers |
| Language versions | mise | One tool to install and switch Node, Python, Go, Java and more per project | Fine |
| Terminal and shell | The desktop's modern terminal, with bash by default and zsh or fish one click away | Familiar for beginners, nicer for pros | Fine |
| Local databases | PostgreSQL, Redis, SQLite, with DBeaver as the visual client | Covers most app development; DBeaver works with all three | Databases fine when started on demand; DBeaver (Java) is heavy, offered not preinstalled |
| API testing | Bruno | Open source, works offline, saves requests as plain files that live in git | Light enough |
| Command-line AI coding agents | Open-source agents that accept an OpenAI-compatible endpoint (for example Aider or OpenCode), pre-set to the built-in engine; cloud agents such as Claude Code as an option | Coding help in the terminal without extra setup or keys | Small local models are weak at multi-step coding; on Lite, defaults to the cloud model when enabled |
| Setup sync | chezmoi | Saves and restores dotfiles and settings across machines, kept in a git repo | Fine |
| Virtual machines | GNOME Boxes (simple), virt-manager (advanced) | Try other OSes safely | Not practical on 4 GB; offered on Standard only |

**AI tie-in:** each of these is also an assistant tool where it helps ("start Postgres", "run my project's tests in a container"), with the usual preview and yes for anything that changes the system.

**Guess, to confirm:** exact picks (Aider vs OpenCode, Bruno vs Hoppscotch) should be re-checked when the bundle is built, since these tools move fast.

## Hardware tiers

A GPU is not required. On an ordinary CPU-only laptop, a 1B model answers at about 18 to 36 tokens per second and a 4B model at about 7, which is fine for short commands ([It's FOSS tests, May 2026](https://itsfoss.com/testing-local-llms-without-gpu)). 16 GB RAM is where CPU-only local AI starts to feel good ([PopularAI, Jul 2026](https://www.popularai.org/p/best-cpu-only-local-llm-2026)).

| Tier | Typical machine | Edition | Default model | Expected feel |
| --- | --- | --- | --- | --- |
| Old | 4 GB RAM, dual-core, HDD | Lite | Cloud, or a 0.6B to 1B model for commands only | Commands OK, chat slow |
| Modest | 8 GB RAM, 4-core, SSD | Lite or Standard | 1B to 3B model (e.g. Qwen 3.5 2B, Gemma 4 E2B, Llama 3.2 3B) | Good for commands and short answers |
| Recommended | 16 GB RAM, 6+ cores | Standard | 4B model (e.g. Qwen 3.5 4B, Phi-4-mini) | Good everyday assistant |
| Strong | 32 GB RAM or a GPU / NPU | Standard | 7B to 8B model | Close to cloud for most tasks |

All models use 4-bit quantization (Q4\_K\_M) with a modest context (4K to 8K tokens). Disk: plan for 25 GB for the OS plus 1 to 5 GB per model. The installer should detect RAM and pick the tier automatically.

**Guess:** the model names above are good picks as of late 2026, but small models change every few months, so the OS should treat the default model as a setting that updates, not something baked in.

### Old Intel Macs (reference machine: MacBook Air 2013)

Old Intel Macs are a supported target, and the 2013 MacBook Air is the reference test machine for the Lite edition. Linux runs well on it today, but three parts need extra drivers that a normal Ubuntu ISO does not set up, so the OS must handle them for the user.

The machine (from memory, approximate): dual-core Intel Core i5 or i7 (Haswell, 1.3 to 1.7 GHz), 4 or 8 GB RAM that cannot be upgraded, 128 to 512 GB SSD, Intel HD 5000 graphics. Its CPU supports AVX2, which llama.cpp and whisper.cpp use to run faster.

| Part | Works out of the box? | What our OS does |
| --- | --- | --- |
| Wi-Fi (Broadcom BCM4360) | No | Installs Broadcom's "wl" driver (broadcom-sta-dkms) during setup and blocks the conflicting b43 driver ([Ubuntu 26.04 on a 2014 MacBook](https://deepakness.com/raw/ubuntu-macbook-setup/), [Ubuntu Discourse](https://discourse.ubuntu.com/t/how-do-i-get-the-broadcom-bcm4360-wi-fi-working-on-an-imac14-2-with-ubuntu-26-04/88103)) |
| FaceTime HD camera | No | Builds the community facetimehd driver; its firmware comes from Apple, so it is downloaded on the user's machine, not shipped in the ISO |
| Fans and heat | Partly | Installs mbpfan, a fan controller for Macs |
| Keyboard | Yes | Sets the Command key to act like Ctrl for common shortcuts, and the function row to brightness and volume by default |
| Trackpad | Yes | Turns on tap-to-click, natural scrolling and two-finger right-click by default |
| Booting from USB | Yes | Install guide shows holding the Option key at startup to pick the USB drive |

These become a **Mac support pack**: the installer detects Apple hardware and sets it all up, so the user never sees a terminal. Because the Wi-Fi driver is not in the default install, the offline ISO must carry it (license permitting) or the user needs a phone hotspot over USB or an Ethernet adapter during setup. **To check:** whether Broadcom's license lets us include the driver in our ISO.

**What AI can run locally on it (guesses, to test on Naveen's Mac, which has 4 GB RAM):**

- **Voice in:** yes, locally. A small speech-to-text model (whisper.cpp tiny or base, English) should keep up with short commands on this CPU.
- **Voice out:** yes, locally. Piper is light enough for old CPUs.
- **Commands ("turn on dark mode"):** possible locally on 4 GB with the smallest model (about 0.6B, roughly 0.5 GB) loaded only while the user is talking, push-to-talk instead of a wake word, and Xfce to keep the desktop light. Expect a second or two per command. 8 GB Macs get a 1B to 2B model.
- **Open-ended chat and "fix my computer":** best sent to the optional cloud model on this machine. This makes the cloud option important for old Macs, which feeds into the open question about cloud in v1.
- **Development tip:** 4 GB is enough to test the prototype but tight to build it on (a code editor, browser and model at once). If a newer machine is available, write the code there and use the MacBook Air as the low-end test machine. Otherwise it still works, just slower.

## Building and shipping the ISO

The OS is Ubuntu plus our own packages, so "building the distro" mostly means packaging our pieces well and baking them into an installer image.

1. **Package our software as .deb files** (the AI service, the assistant app, the tool plugins, the Mac support pack, the inference service, Nabsun, the theme). Host them in a Launchpad PPA or our own apt repository, so every installed machine gets updates through the normal updater.
2. **Prototype the ISO with Cubic**, a graphical tool that unpacks an Ubuntu ISO, lets you add packages and settings in a chroot, and repacks it ([Linux Magazine guide](https://www.linux-magazine.com/Online/Features/Cubic)). Good for the first few builds by hand.
3. **Automate with live-build or a script in CI** once the contents settle, so every ISO is rebuilt the same way from a config file in git. GitHub Actions can build an ISO on each release tag.
4. **Do not bake models into the ISO.** Keep the ISO near normal size (about 4 to 6 GB) and download the right model on first boot, after the installer detects the hardware. Offer an "offline" ISO with one small model for people without good internet.
5. **Test in virtual machines** (GNOME Boxes or QEMU) at each hardware tier, then on real old hardware, including the 2013 MacBook Air (Wi-Fi, camera, sleep and fans need real-machine testing).
6. **Ship**: ISO plus checksum and signature on a simple website, a one-page install guide with screenshots, and a forum or Discord for help.

Legal note: Ubuntu's trademark policy does not allow calling a remix "Ubuntu", so the OS ships as Sunay OS with its own logo, and says "based on Ubuntu".

## Similar projects

Several AI distros already exist, but none has become the obvious "AI OS for normal people". Most target developers, need big hardware, or bolt a chatbot on top. That gap is the opening.

| Project | Base | What it does | Lesson for us |
| --- | --- | --- | --- |
| [Ubuntu itself](https://discourse.ubuntu.com/t/the-future-of-ai-in-ubuntu/81130/1) | Ubuntu | Inference snaps, on-device dictation, agent features planned with scoped permissions and audit trails | Reuse their model packaging; our value is the everyday-user experience on top |
| [KORA](https://www.phoronix.com/news/KORA-OS) (announced Nov 2026) | Linux, distro not named | Models and agents built into the OS; PC release in 2027 | A funded company sees the same idea, so move fast and stay focused on beginners and old PCs |
| [Linux-AI OS 1.0 Star](https://pasqualepillitteri.it/en/news/17277/linux-ai-os-1-0-star-local-ai-not-first-distro) (Jul 2026) | Mint / LMDE, Cinnamon | Ollama + Llama assistant: system status, launch and install apps, command preview before risky actions | Very close to our v1; its confusing hardware requirements show the value of auto-detected tiers |
| [MakuluLinux](https://itsfoss.com/ai-focused-linux-distros/) | Own | "Electra" floating assistant; cloud backend with no API key, falls back to local | No-key cloud is great for beginners but someone must pay for it |
| [Gnoppix](https://itsfoss.com/ai-focused-linux-distros/) | Debian | Air-gapped local AI (Mistral 7B), privacy tools | Privacy is a real selling point |
| [Deepin](https://itsfoss.com/ai-focused-linux-distros/) | Own | AI in search, mail and browser; natural-language file search | Find by meaning is a proven everyday feature |
| [Omarchy](https://itsfoss.com/ai-focused-linux-distros/) | Arch | Pick a coding agent (Claude Code, Codex) that troubleshoots and builds | Shows agent-driven troubleshooting, but for developers |
| [Newelle](https://phoronix.com/news/gnome-ai-newelle-1.2) | App for GNOME (Flathub) | Assistant with llama.cpp/Ollama, document search, command execution, MCP support | Candidate to fork or learn from for our assistant app |

**Build versus borrow:** the assistant window could start as a fork of Newelle rather than from scratch. The tool layer should use MCP (Model Context Protocol), the common standard for giving models tools, so any local or cloud model can drive the same tools.

## Roadmap and first prototype

Start with a voice-controlled settings app on normal Ubuntu, not a whole OS. It proves the hardest part (speech in, safe action out) in about six weeks, and every later phase reuses it.

Prototype first, 1.0 in about ten months (durations are guesses):

| Phase | When | Contents | Gate to pass before the next phase |
|---|---|---|---|
| **1. Prototype** | weeks 1 to 6 | Push-to-talk app on normal Ubuntu; offline speech to text; small local model; 5 settings tools; preview and undo | 8 of 10 spoken commands work |
| **2. Alpha ISO** | months 2 to 4 | AI service package; assistant window; wake word and replies; Explain this; find by meaning; first ISO with Cubic | Runs well on an 8 GB laptop |
| **3. Public beta** | months 5 to 7 | Fix my computer; dictation anywhere; optional cloud model; Lite edition (Xfce); auto hardware tiers; testers on old PCs | 10 non-technical testers for a week |
| **4. Version 1.0** | months 8 to 10 | Voice control of apps; install apps by asking; automated ISO builds; signed releases; website and guides | |

Each phase ends at a gate; if it is not met, fix that before moving on. The durations assume one or two people working part-time and are guesses.

### The first prototype

Goal: hold a key, say "turn on dark mode" or "make the text bigger", see a preview card, and have it happen, all offline.

1. Install Ubuntu 26.04 in a virtual machine (no custom ISO yet).
2. Install Ollama with a 2B to 4B model and whisper.cpp with a small English model.
3. Write a small Python service that records audio while a key is held, transcribes it, and sends the text to the model with five tools: dark mode, text size, volume, Wi-Fi on/off, open an app.
4. Show each proposed action in a small GTK window with Yes / No, apply it, and keep an undo list.
5. Add Piper so the result is also spoken.
6. Test with 10 everyday phrasings per tool, including mumbled and non-native accents, and count how many work.

What Naveen needs to build it: one PC with 16 GB RAM (8 GB works with a smaller model), basic Python, and Git. No GPU.

## Sources

- [The future of AI in Ubuntu](https://discourse.ubuntu.com/t/the-future-of-ai-in-ubuntu/81130/1), Ubuntu Discourse, Apr 2026
- [5 Linux Distros Bringing AI to Your Desktop](https://itsfoss.com/ai-focused-linux-distros/), It's FOSS, Oct 2026
- [KORA announced as Linux desktop OS](https://www.phoronix.com/news/KORA-OS), Phoronix, Nov 2026
- [Linux-AI OS 1.0 Star](https://pasqualepillitteri.it/en/news/17277/linux-ai-os-1-0-star-local-ai-not-first-distro), Sep 2026
- [Newelle 1.2 for GNOME](https://phoronix.com/news/gnome-ai-newelle-1.2), Phoronix, Jan 2026
- [Ollama vs LM Studio vs llama.cpp](https://machinelearningmastery.com/ollama-vs-lm-studio-vs-llama-cpp-which-local-ai-runtime-should-you-use-in-2026/), Machine Learning Mastery, 2026
- [Testing local LLMs without a GPU](https://itsfoss.com/testing-local-llms-without-gpu), It's FOSS, May 2026
- [Best CPU-only local LLMs in 2026](https://www.popularai.org/p/best-cpu-only-local-llm-2026), PopularAI, Jul 2026
- [Local AI Weekly #10: offline speech-to-text on Linux](https://itsfoss.com/newsletter/local-ai-weekly-10/), It's FOSS, Nov 2026
- [Creating custom Ubuntu images with Cubic](https://www.linux-magazine.com/Online/Features/Cubic), Linux Magazine
- [Ubuntu 26.04 on a mid-2014 MacBook Pro](https://deepakness.com/raw/ubuntu-macbook-setup/), Broadcom Wi-Fi, FaceTime camera and fan setup
- [Broadcom BCM4360 Wi-Fi on Ubuntu 26.04](https://discourse.ubuntu.com/t/how-do-i-get-the-broadcom-bcm4360-wi-fi-working-on-an-imac14-2-with-ubuntu-26-04/88103), Ubuntu Discourse
