# SunayOS
SunayOS — an AI-native operating system where intelligence is built into the core, not bolted on.

Sunay OS is an everyday-user Linux distribution based on Ubuntu 26.04, with voice as a first-class way in, a built-in local AI engine, and every action previewed and undoable. Basic desktop features always work, with or without AI. A Lite edition (Xfce) supports old machines such as a 2013 MacBook Air with 4 GB RAM.

## Plan and requirements

The full plan and requirements (features, base distro, architecture, inference engine, models, apps, hardware tiers including old Macs, ISO build, roadmap) are in [`docs/PLAN.md`](docs/PLAN.md).

## What's here

| Folder | What it is | Status |
|---|---|---|
| [`sunay-voice/`](sunay-voice/) | First prototype: press a key, speak, approve, and a setting changes. Offline (whisper.cpp, Qwen 3.5 on llama.cpp, Piper), with undo. Runs on stock Ubuntu / Xubuntu. | v0.1, needs real-hardware testing |

Start with [`sunay-voice/README.md`](sunay-voice/README.md).
