# Sunay voice: the first Sunay OS prototype

Press a key, say **"turn on dark mode"** or **"make the text bigger"**, check the card, click **Yes**, and it happens. All offline, on the computer itself, with an **Undo** button.

This is the first step of the Sunay OS plan: prove the hardest part (speech in, safe action out) on stock Ubuntu before building a whole OS. Everything here is reused later as the OS's built-in assistant.

```
 Ctrl+Alt+V ─► microphone ─► whisper.cpp ─► "make the text bigger"
                                                    │
                    local Qwen 3.5 (llama.cpp) ◄────┘   picks ONE vetted tool + arguments
                                │
                     ┌──────────▼──────────┐
                     │ Change text size     │   preview card (GTK)
                     │ from 100% to 125%?   │   Yes / No
                     └──────────┬──────────┘
                                ▼
         gsettings / xfconf / wpctl / nmcli / gio   ─►  "Text size is now 125%."  (Piper speaks it)
                                                         Undo list + action log
```

## What it can do (v0.1)

| Say something like | Tool | Asks first? | Undo |
|---|---|---|---|
| "dark mode on", "the screen is too bright at night" | dark mode | yes | yes |
| "make the text bigger", "font 150 percent", "reset the font" | text size | yes | yes |
| "louder", "mute", "volume 30" | volume | yes | yes |
| "turn off Wi-Fi" (warns if you are online through Wi-Fi) | Wi-Fi on/off | yes | yes |
| "open the calculator", "open the browser" | open an app | no, opening changes nothing | no |
| "undo that", "put it back" | undo | no | |
| "why did my sound stop?", "is Wi-Fi connected?", "how much disk space is left?" | desktop diagnostics | no | |

Anything else gets a short spoken "here's what I can help with". Works on **GNOME** (Ubuntu, Standard edition) and **Xfce** (Xubuntu, Lite edition for 4 GB machines).

### Safety rules already in place
- The model never runs commands. It can only pick one of the tools above; arguments are checked against a fixed schema, unknown arguments are dropped, and anything else is refused.
- Every change shows a preview card first and goes on an undo list.
- The local action log records request, decision, action and desktop microphone session events. By default it omits transcripts, arguments, previews and error details. Set `detailed_logging = true` under `[privacy]` in your config and restart the assistant to opt into those details. Existing log entries are retained. Undo history is stored separately.
- Runs as your user, never root. The control socket is private to your user. Models listen on 127.0.0.1 only.
- Turning the assistant off never touches the normal Settings app: every setting still works without AI.

## Install

On **Ubuntu 26.04** (GNOME) or **Xubuntu 26.04** (Xfce), as your normal user:

```bash
git clone https://github.com/naveenalavilli/SunayOS.git
cd SunayOS/sunay-voice
bash scripts/install.sh       # picks "lite" on machines with 6 GB RAM or less
"${XDG_DATA_HOME:-$HOME/.local/share}/sunay-voice/venv/bin/sunay-voice" doctor
```

Then press **Ctrl+Alt+V** and talk. Listening stops by itself when you stop speaking (or press the key again).

What the installer does:
1. `apt install`s the small system pieces (GTK bindings, `arecord`, `wpctl`, `nmcli`, compilers).
2. Builds pinned revisions of **llama.cpp** and **whisper.cpp** from source for this computer's CPU (no GPU needed).
3. Downloads models: Qwen 3.5 **0.8B** (Lite, about 0.5 GB), **2B** (8 GB RAM) or **4B** (16 GB+), Whisper `base.en` (about 150 MB), Piper voice `en_US-lessac-medium` (about 60 MB).
4. Installs the assistant in its own environment under `~/.local/share/sunay-voice`.
5. Starts three user services and the assistant:
   - `sunay-llm`: local model, OpenAI-compatible API at `http://127.0.0.1:8080/v1`
   - `sunay-stt`: speech recognition at `http://127.0.0.1:8178`
   - `sunay-gateway`: **Ollama-compatible API** at `http://127.0.0.1:11434`, so apps written for Ollama (Nabsun, editor plugins) can use the same built-in model. Skipped if Ollama itself is installed.
6. Binds Ctrl+Alt+V and adds the assistant to autostart.

Options: `--profile lite|standard`, `--no-apt`, `--skip-build`, `--skip-models`. Run it again any time to update.

The Whisper and Qwen downloads use pinned model revisions. Setup checks cached and new files against the SHA-256 digests published for those revisions. If a cached file is damaged, setup replaces it after a verified download succeeds. Piper voice downloads use Piper's own downloader.

Re-running setup restarts the inference services when a systemd user session is available. Sign out and back in after updating to reload an already-running desktop assistant. The talk shortcut uses the installed Python environment directly. If `sunay-voice` is unavailable on your shell's PATH after setup, use the full path shown above.

**Build on the new computer, test on the MacBook Air.** Run the installer on each machine; the engines are compiled for that machine's CPU, so don't copy binaries between them. On the 2013 MacBook Air the build takes a while.

## Use

| Command | What it does |
|---|---|
| `sunay-voice talk` | start/stop listening (this is what Ctrl+Alt+V runs) |
| `sunay-voice dictate` | record a short passage and preview it for copying |
| `sunay-voice type make the text bigger` | send a typed request to the running assistant |
| `sunay-voice undo` | undo the last change |
| `sunay-voice history` / `history --log` | what can be undone / the full action log |
| `sunay-voice privacy` | open recent assistant and microphone activity, and pause or resume Sunay AI |
| `sunay-voice ai off\|on\|status` | pause or resume Sunay AI for this desktop account, or check its current preference |
| `sunay-voice try` | type requests in the terminal, no window or microphone (good for testing) |
| `sunay-voice listen` | one voice request in the terminal, prints timings |
| `sunay-voice eval -v` | score the model on 70 test phrasings; changes nothing |
| `sunay-voice doctor` | check everything is installed and running |
| `sunay-voice shortcut --binding '<Super>space'` | choose another talk key |

The card also has a text box, so typing works as well as talking.

Select **Dictate** or run `sunay-voice dictate` to record a short passage. Review the result and select **Copy transcript**, then paste it into your app. Dictation uses local speech recognition, skips the language model and desktop tools, and keeps transcript text out of the action log.

Copy an error or passage and click **Explain copied text** for a plain-language explanation. Alternatively, run `sunay-voice explain-window` and focus the target window within three seconds to explain its AT-SPI text. The window reader skips editable and password fields. Explanations use a loopback model endpoint and have no desktop tools.

To search a folder of text documents, run a local OpenAI-compatible embedding server and specify its endpoint and model:

```sh
sunay-voice search ~/Documents "travel arrangements" \
  --endpoint http://127.0.0.1:8081/v1/embeddings --model YOUR_EMBEDDING_MODEL
```

Search ranks excerpts from up to 128 visible Markdown, reStructuredText, and text files. It prints paths and keeps no persistent index.

Settings: `~/.config/sunay-voice/config.toml` overrides [`sunay_voice/default.toml`](sunay_voice/default.toml). For example, to use Ollama instead of the built-in engine:

```toml
[llm]
base_url = "http://127.0.0.1:11434/v1"
model = "qwen3.5:0.8b"
```

## The prototype gate

The plan's gate: **8 of 10 everyday phrasings work for every tool**. `sunay-voice eval` runs 10 phrasings per tool (casual, indirect, misheard, non-native wording) plus undo and requests that must be refused, and prints a score per tool:

```
tool              right   of   score
open_app              9   10     90%
...
Gate (80% per tool): PASSED
```

Please add phrasings in your own words and accent to [`sunay_voice/phrases.toml`](sunay_voice/phrases.toml). Then try the real thing with the microphone, 10 times per tool, and note what fails.

## Develop

```bash
cd sunay-voice
python3 -m venv --system-site-packages .venv && . .venv/bin/activate
pip install -e '.[dev]'
pytest                       # no desktop, model or microphone needed
```

Layout:

```
sunay_voice/
  assistant.py     words in -> one checked tool call -> preview -> apply -> undo list
  llm.py           OpenAI-compatible client + tool-call parsing (also catches calls small models put in text)
  tools/           vetted GNOME and Xfce tools, including diagnostics.py
  privacy.py       local GTK activity dashboard
  audio.py         arecord + "stop when quiet"
  stt.py, tts.py   whisper.cpp and Piper
  ui.py, daemon.py GTK 3 card + local socket for the shortcut
  gateway.py       Ollama-compatible API in front of llama-server
  evaluate.py      the 8-of-10 gate; phrases.toml has the test sentences
services/          systemd user units + autostart entry
scripts/install.sh
tests/
```

Adding a tool: write a class in `sunay_voice/tools/` with `plan()`, `apply()` and `restore()`, add it to `TOOL_CLASSES`, and add 10 phrasings to `phrases.toml`.

## Status and guesses to check

Tested so far: the unit tests, the GTK card and the full daemon loop (typed request -> preview -> Yes -> change -> Undo) on a virtual display with a pretend desktop and model. **Not yet tested on a real Ubuntu 26.04 desktop, real microphone or real Qwen model.** Guesses marked `GUESS` in the code, to confirm on real hardware:

- Ctrl+Alt+V as the talk key.
- Q4_K_M model files, temperature 0.2, Whisper `base.en` on both profiles, and the silence threshold.

Decided (2026-12-09): listening starts on a key press and stops by itself on silence; true hold-to-talk comes later through the OS service (Wayland doesn't give apps that keyboard access). Opening an app runs without asking.
- Xfce dark mode switches the GTK theme to its `-dark` version (or Adwaita-dark); the window border theme stays as it is.
