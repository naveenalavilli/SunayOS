# Privacy and permissions

| Operation | What Sunay does |
| --- | --- |
| Voice requests | Records when explicitly activated and stops on silence or a second press. By default, the microphone audio goes to local Whisper. |
| Settings changes | Shows a preview before applying a supported change and offers undo. App launches and read-only diagnostics run directly. |
| Explain copied text | Reads the clipboard when you click the button, passes a bounded excerpt to the loopback language-model endpoint, and displays its answer without calling desktop tools. |
| Activity | Stores event metadata locally by default. Detailed transcripts and tool arguments are opt-in. Undo history is stored separately. |
| Coding connections | Opens the provider's native terminal for sign-in or interactive coding. The CLI manages credentials and applies its own project permissions and account settings. |

Run `sunay-voice privacy` to see recent activity and pause or resume Sunay AI. The default log location is `~/.local/state/sunay-voice/actions.log`. See the [voice configuration reference](../../sunay-voice/README.md) for logging and inference settings.

Software and model downloads require internet access. The default Sunay assistant uses localhost after setup. Configuring a remote inference server or starting a provider CLI changes where the corresponding operation is processed. Review the selected provider's settings before submitting project or personal information.

Per-app attribution, cloud transfer history, and the system-keyring account dashboard are tracked in [release coverage](../RELEASE-COVERAGE.md).
