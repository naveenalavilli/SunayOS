# Sunay OS

[Visit the product website](https://naveenalavilli.github.io/SunayOS/)

Sunay OS is an Ubuntu 26.04-based Linux desktop in development, with offline voice controls and a shared local AI engine. The assistant previews settings changes and offers undo. Lite uses Xfce and targets older PCs, including the 2013 MacBook Air.

## Plan and requirements

Start with the [documentation hub](docs/README.md) for installation, development, troubleshooting, and releases. See the [feature overview](FEATURES.md) for what's available and planned, and the [release checklist](docs/RELEASE-COVERAGE.md) for validation status.

## What's here

| Folder | What it is | Status |
|---|---|---|
| [`sunay-voice/`](sunay-voice/) | First prototype: press a key, speak, approve, and a setting changes. Offline (whisper.cpp, Qwen 3.5 on llama.cpp, Piper), with undo. Runs on stock Ubuntu / Xubuntu. | v0.1, needs real-hardware testing |
| [`desktop/`](desktop/) | Standard and Lite desktop setup, app bundles, and Mac support. | Needs Linux desktop validation |
| [`iso/`](iso/) | Development media tooling. | Standard and Lite images built, live boot testing pending |
| [`website/`](website/) | Static product site. | Published on GitHub Pages |

Start with the [desktop setup guide](desktop/README.md) for the app bundle and assistant, or the [voice assistant guide](sunay-voice/README.md) for the standalone prototype.

## Development and testing

Start testing on a stock Ubuntu or Xubuntu desktop. CI checks installer syntax, builds and installs the Python wheel, runs the prototype tests, and exercises ISO assembly with a small fixture. Both development ISOs have passed checksum and boot catalog checks. Live boot and installation testing are pending. See the [ISO guide](iso/README.md) for how to build development media.

See the [release guide](docs/RELEASING.md) for dry runs, release assets, and version-tagged draft releases.

On the desktop test machine, follow the prototype install guide and run `sunay-voice doctor`. Run `sunay-voice eval -v` against the installed local model to check how well it routes typed requests. Then disconnect from the internet and try ten spoken requests for each supported tool, including diagnostics. Record the desktop, hardware, model, success count per tool, and any failures. Check that declining a settings change leaves it untouched and that undo restores the prior value after approval. The spoken gate is at least eight successes per tool.

## License

Sunay OS source code is distributed under the [Apache License 2.0](LICENSE). Third-party components and models retain their own licenses.
