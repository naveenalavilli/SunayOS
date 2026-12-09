# Sunay OS development media

The Lite development ISO has passed checksum, BIOS and UEFI boot catalog, and embedded setup checks. The [product website](https://naveenalavilli.github.io/SunayOS/#get-started) has the three ISO downloads, SHA-256 checksum, and installation steps. Live boot and installation testing are pending.

Build on Linux with Bash, coreutils and xorriso. Use a verified Ubuntu 26.04 amd64 desktop ISO for Standard or a verified Xubuntu 26.04 amd64 desktop ISO for Lite. Supply its upstream SHA-256 digest.

```sh
bash iso/build.sh standard ubuntu-desktop-amd64.iso "$BASE_SHA256" SunayOS-standard.iso
bash iso/build.sh lite xubuntu-desktop-amd64.iso "$LITE_BASE_SHA256" SunayOS-lite.iso
```

Each build adds the Sunay desktop setup, app bundle, Mac support, and voice installer under `/sunay` and writes a SHA-256 sidecar. The upstream installer and live desktop are used as shipped. After installing the desktop, mount the media in the installed system and run `bash /path/to/mounted/media/sunay/setup.sh` from your desktop account. Pass `--plan` to preview setup or `--developer` to include developer apps. Setup requires internet for dependencies, inference engines, and models. The assistant is designed to run offline after setup.

Before distributing an image, boot it under BIOS and UEFI, install to a disposable disk, run Sunay setup and the prototype acceptance procedure, and run the plan’s AI-off desktop checks. This development media does not yet include automatic assistant installation, signed releases, or the full v1 feature set.
