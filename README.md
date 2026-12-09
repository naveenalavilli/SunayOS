# SunayOS
SunayOS — an AI-native operating system where intelligence is built into the core, not bolted on.

Sunay OS is an everyday-user Linux distribution based on Ubuntu 26.04, with voice as a first-class way in, a built-in local AI engine, and every action previewed and undoable. Basic desktop features always work, with or without AI. A Lite edition (Xfce) supports old machines such as a 2013 MacBook Air with 4 GB RAM.

## Plan and requirements

See the [feature overview](FEATURES.md) for what's available and planned, the [product plan](docs/PLAN.md) for requirements, and the [release checklist](docs/RELEASE-COVERAGE.md) for validation status.

## What's here

| Folder | What it is | Status |
|---|---|---|
| [`sunay-voice/`](sunay-voice/) | First prototype: press a key, speak, approve, and a setting changes. Offline (whisper.cpp, Qwen 3.5 on llama.cpp, Piper), with undo. Runs on stock Ubuntu / Xubuntu. | v0.1, needs real-hardware testing |
| [`desktop/`](desktop/) | Standard and Lite desktop setup, app bundles, and Mac support. | Needs Linux desktop validation |
| [`iso/`](iso/) | Development media tooling. | Lite ISO built, boot testing pending |

Start with the [desktop setup guide](desktop/README.md) for the app bundle and assistant, or the [voice assistant guide](sunay-voice/README.md) for the standalone prototype.

## First build milestone

The first Sunay OS build runs the assistant on a stock Ubuntu or Xubuntu desktop. CI checks installer syntax, builds and installs the Python wheel, and runs the prototype tests. This gives us a build check before we package the assistant for an ISO.

On the desktop test machine, follow the prototype install guide and run `sunay-voice doctor`. Run `sunay-voice eval -v` against the installed local model to check how well it routes typed requests. Then disconnect from the internet and try ten spoken requests for each supported tool, including diagnostics. Record the desktop, hardware, model, success count per tool, and any failures. Check that declining a settings change leaves it untouched and that undo restores the prior value after approval. The spoken gate is at least eight successes per tool.

## License

Sunay OS source code is distributed under the [Apache License 2.0](LICENSE). Third-party components and models retain their own licenses.
