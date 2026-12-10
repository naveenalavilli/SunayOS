# Develop and test Sunay OS

Use the [feature overview](../../FEATURES.md) and [release coverage](../RELEASE-COVERAGE.md) to identify current behavior and open work. The [product plan](../PLAN.md) includes proposed designs and future scope.

## Local checks

From the repository root, preview edition setup, then run the Python suite in an isolated environment:

```sh
bash desktop/setup.sh standard --developer --plan
bash desktop/setup.sh lite --without-voice --plan
cd sunay-voice
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest -q
```

GTK, systemd, the microphone, and desktop tools require a Linux desktop session for end-to-end testing. The [voice guide](../../sunay-voice/README.md) covers local model evaluation and the prototype's spoken-command gate. Use the [desktop acceptance tests](../release/desktop-acceptance.md) for release evidence.

## CI and documentation

- Voice CI builds and installs the wheel, runs pytest, and exercises GTK in a virtual display.
- Desktop CI checks which packages each setup plan selects.
- ISO CI assembles and extracts both edition profiles from a small fixture. A live boot is a separate check.
- The Nabsun workflow builds a pinned Linux Debian package and verifies installation and browser associations on Ubuntu CI.
- Pages publishes the static files in [`website/`](../../website/) when they change on `main`.

Update the relevant guide, [feature overview](../../FEATURES.md), [release coverage](../RELEASE-COVERAGE.md), and product site when changing user-visible behavior. Link to verification evidence when checking off a release requirement.
