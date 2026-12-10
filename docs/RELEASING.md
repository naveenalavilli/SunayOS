# Preparing a Sunay OS release

Use the [desktop acceptance runbook](release/desktop-acceptance.md) to collect boot and installation evidence for a release image. Track open requirements in [release coverage](RELEASE-COVERAGE.md).

Run **Prepare Sunay OS release** manually from the repository's Actions tab for a dry run. It checks the voice app on Linux, opens the GTK privacy window in a virtual display, checks the desktop setup plans, and assembles and extracts both edition profiles from a small ISO fixture. It then builds the source archive and voice wheel, verifies their SHA-256 checksums, and tests the packaged setup and installed command. Download the resulting `sunay-release-assets` artifact from the workflow run.

To prepare a draft release, push a version tag such as `v0.1.0-preview.1` on the commit you want to release. The workflow runs the same checks before creating the draft and attaching its assets. Review the generated notes and artifact list on GitHub before publishing. Tags with a prerelease suffix are marked as prereleases.

The assets are the source archive, Python wheel, Nabsun amd64 Debian package, and `SHA256SUMS`. The Nabsun package must pass installation and default-browser registration checks before being included. Full Ubuntu and Xubuntu images are built separately. The current Lite image exceeds GitHub's 2 GiB per-asset limit, and the CI fixture checks assembly rather than boot. See the [ISO guide](../iso/README.md) and [release checklist](RELEASE-COVERAGE.md) before distributing an image.
