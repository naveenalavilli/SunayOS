# Install Sunay OS

| Edition | Base | How to get it |
| --- | --- | --- |
| Standard | Ubuntu 26.04 LTS with GNOME | [Build the development image](../../iso/README.md), or run Standard setup on an existing Ubuntu desktop. |
| Lite | Xubuntu 26.04 LTS with Xfce | [Download the amd64 preview and follow the USB guide](https://naveenalavilli.github.io/SunayOS/#get-started), or run Lite setup on an existing Xubuntu desktop. |

Both development images contain the upstream live desktop and installer, with Sunay setup under `/sunay`. The preview is intended for a VM or a spare computer while live installation and hardware validation are pending.

## Use development media

Follow the [download and USB instructions](https://naveenalavilli.github.io/SunayOS/#get-started) to join the Lite files, verify the SHA-256 checksum, and write a USB drive. Back up the target computer before installing. The upstream installer handles disk selection and partitioning.

After installing the base desktop, sign in as your normal desktop user. Mount the media, open a terminal in its `sunay` folder, and preview setup:

```sh
bash setup.sh --plan
```

Run `bash setup.sh` to install the selected edition. Setup downloads app packages and AI models and may ask for administrator access for system packages. Pass `--developer` to include the developer bundle or `--without-voice` to skip the voice assistant.

## Use an existing Ubuntu or Xubuntu desktop

From a Sunay OS source checkout, preview and install the edition that matches your desktop:

```sh
bash desktop/setup.sh standard --plan
bash desktop/setup.sh standard
```

Use `lite` in place of `standard` on Xubuntu. For Nabsun, official VS Code, and hardware-specific options, see the [desktop setup reference](../../desktop/README.md).

For interactive setup, run `bash desktop/welcome.sh`. It asks about the edition and app bundle, shows the installation plan, and waits for approval.

## Check the first run

Run `sunay-voice doctor` after setup and try the configured talk shortcut. If the shell cannot find the command immediately after installation, use the full executable path printed by setup. Check [troubleshooting](../operations/troubleshooting.md) if an endpoint, microphone, or shortcut fails.
