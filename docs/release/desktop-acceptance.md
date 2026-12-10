# Desktop acceptance tests

Use this runbook for a specific image and commit. Record the image checksum, edition, boot mode, desktop session type, hardware or VM configuration, and pass, fail, or skipped result for each check. Attach logs or screenshots with personal data removed.

| Environment | Coverage |
| --- | --- |
| Standard VM | BIOS and UEFI boot, installation, GNOME Wayland first run. |
| Lite VM | BIOS and UEFI boot, installation and Xfce first run. |
| Reference Intel MacBook Air | Lite boot and installation, Wi-Fi and fan control, camera status, audio, suspend, and responsiveness. |

## Image and installation

- Compare the downloaded or built ISO to its SHA-256 checksum. Inspect both boot entries and the embedded edition profile.
- Boot the image and reach the live desktop. Install to a disposable VM disk or a spare, backed-up target.
- Boot the installed system, mount the development media, and run Sunay setup from a normal desktop account.
- Run `sunay-voice doctor`. Sign out and back in and check that the intended assistant and inference services start.

## Assistant and desktop

- Test typed input and offline microphone requests. Confirm the microphone indicator, silence stop, previews, declines, spoken replies, and undo. Record at least ten spoken requests per tool and each success count.
- Copy a non-sensitive error and request an explanation. Check that only the explicit clipboard action reads it and that the answer cannot invoke a settings tool.
- Pause AI and verify the assistant and inference endpoints stop. Sign out and back in and verify the pause persists. Test audio, video, networking, Bluetooth, printing, suspend, power, and accessibility through ordinary desktop controls. Resume and verify the assistant works again.
- Launch the applications selected for the edition. If installed, verify Nabsun handles a web link and uses the shared model. Verify coding CLI connections with a test account.

Record results and blockers in [release coverage](../RELEASE-COVERAGE.md). The [release guide](../RELEASING.md) covers packaging and publication.
