# AGENTS.md

Context and working rules for AI coding agents (Claude Code, Cursor, etc.) operating in this repository.

## Project summary

A single-file, local push-to-talk dictation tool. The user holds a key, speaks, releases, and the transcribed text is typed into whatever window is focused. Speech-to-text is done locally with `faster-whisper`; an optional local LLM (via Ollama) cleans up the text. No cloud services, no API keys.

## Layout

```
.
├── dictate.py        # the entire application — all logic lives here
├── requirements.txt  # pinned-ish dependencies
├── README.md         # user-facing docs
├── AGENTS.md         # this file
└── .gitignore
```

## Architecture (read before editing `dictate.py`)

The pipeline is: **mic → faster-whisper → optional Ollama cleanup → keystrokes**.

- A single long-lived `sounddevice.InputStream` runs for the whole session. Audio is only buffered into `_frames` while `_recording` is `True`.
- A `pynput` keyboard `Listener` gates recording: `on_press` of `RECORD_KEY` starts it, `on_release` stops it and kicks off processing.
- Transcription runs on a **separate daemon thread** so the key listener stays responsive. Do not move heavy work back onto the listener callbacks.
- Shared state (`_recording`, `_frames`) is guarded by `_lock`. Preserve this locking when modifying buffering.
- `llm_cleanup()` must always degrade gracefully: if Ollama is unreachable, return the raw transcript. Never let LLM failures crash dictation.

## Conventions

- Keep it a single file unless a feature genuinely warrants a module. Simplicity is a feature here.
- All tunables go in the `CONFIG` block near the top — never hard-code model names, keys, or URLs deeper in the code.
- Standard-library + the five listed deps only. Adding a dependency needs a clear justification and a `requirements.txt` update.
- Cross-platform: code must work on Windows, macOS, and Linux. Prefer `pynput`/`sounddevice` abstractions over OS-specific calls.
- Audio is mono float32 at 16 kHz — Whisper's expected format. Don't change the sample rate without resampling.

## Testing / running

There is no automated test suite (it's interactive and hardware-dependent). To verify changes:

```bash
pip install -r requirements.txt
python dictate.py
# Hold Right Ctrl, say a sentence, release, confirm it types correctly. Esc to quit.
```

When you cannot run hardware-dependent code yourself, state that explicitly rather than claiming it was tested.

## Things to be careful about

- **macOS Accessibility**: typing silently fails without it. If a user reports "nothing types," check this first.
- **Latency**: larger Whisper models and CPU inference are slow. Don't default users into `large-v3` on CPU.
- **No telemetry / no network** beyond the one-time model download and the localhost Ollama call. Don't add analytics or remote calls.

## Reasonable next features (if asked)

- Toggle-to-record mode (press once to start, again to stop) as an alternative to push-to-talk.
- Spoken commands ("new line", "delete that").
- A small system-tray indicator showing record/idle state.
- Per-app config profiles.