# Operations and troubleshooting

Run these commands from the account that installed Sunay. The assistant and its inference services are per-user.

| Symptom | Check |
| --- | --- |
| The assistant command is missing | Use the installed executable path printed by setup. On a default installation, it is `~/.local/share/sunay-voice/venv/bin/sunay-voice`. |
| The talk shortcut does nothing | Run `sunay-voice ai status` and `sunay-voice doctor`. Confirm you are in a graphical session, then try `sunay-voice talk` and check the desktop shortcut settings. |
| The assistant cannot reach the local model | Inspect the user units and their logs below. Check that setup downloaded models and that the account has enough free space and memory. |
| The Ollama-compatible port is already occupied | Sunay setup can skip its gateway when another program uses port 11434. Check which service owns that port before configuring a client. |
| Wi-Fi is unavailable before setup on a supported Intel MacBook Air | Use Ethernet or USB tethering to fetch the driver and matching kernel headers. See the [Mac setup notes](../../desktop/README.md). |

```sh
sunay-voice doctor
systemctl --user status sunay-llm.service sunay-stt.service sunay-gateway.service
journalctl --user -u sunay-llm.service -u sunay-stt.service -u sunay-gateway.service -b --no-pager
```

The default endpoints are the language model at `127.0.0.1:8080`, speech transcription at `127.0.0.1:8178`, and the optional Ollama-compatible gateway at `127.0.0.1:11434`.

## Pause and recover

Open `sunay-voice privacy` and select **Pause AI**, or run `sunay-voice ai off`. Use the normal desktop settings to make any urgent changes. Resume with the dashboard or `sunay-voice ai on`. The pause preference persists for the account. Live sign-out and reboot testing remains in the [release checklist](../RELEASE-COVERAGE.md).

If you report an issue, include the edition, session type, hardware and RAM, setup command, and the relevant error. Review logs before sharing them, especially when detailed logging is enabled. Use the [public issue tracker](https://github.com/naveenalavilli/SunayOS/issues) for non-sensitive issues.

## Restore Sunay configuration

```sh
sunay-voice recovery snapshot
sunay-voice recovery list
sunay-voice recovery restore SNAPSHOT_ID
```

Restore backs up the current configuration before replacing it. Sign out and back in to reload the settings. Snapshots cover Sunay's `config.toml` and may contain credentials you placed there. Keep them private. System snapshots and OS rollback remain open.
