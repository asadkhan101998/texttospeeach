# texttospeeach
# 🎙️ Voice Dictation

A free, fully-local push-to-talk dictation tool. **Hold a key, speak, release — and it types your words into whatever application is focused** (browser, Word, chat, code editor, anything). Optionally pipes the transcription through a local LLM to clean up punctuation and filler words.

No API keys. No cloud. No subscription. Everything runs on your machine.

---

## How it works

```
microphone ──► faster-whisper (local STT) ──► [optional local LLM cleanup] ──► typed at your cursor
```

1. **Capture** — your mic is recorded while you hold the record key.
2. **Transcribe** — [faster-whisper](https://github.com/SYSTRAN/faster-whisper) turns speech into text, offline.
3. **Clean up (optional)** — if [Ollama](https://ollama.com) is running, a local LLM fixes punctuation/capitalization and strips "um"s and false starts. If it isn't, the raw transcription is used instead.
4. **Type** — the result is sent as real keystrokes to the focused window, so it works in *any* app.

---

## Requirements

- Python 3.9+
- A microphone
- (Optional) [Ollama](https://ollama.com) for LLM cleanup
- (Optional) An NVIDIA GPU for faster transcription

---

## Installation

```bash
pip install -r requirements.txt
```

**Linux** also needs PortAudio:

```bash
sudo apt install portaudio19-dev
```

**macOS** — grant your terminal/IDE both **Microphone** and **Accessibility** permissions under *System Settings → Privacy & Security*. Without Accessibility, the typing step is silently blocked.

---

## Usage

```bash
python dictate.py
```

| Action | Key |
| --- | --- |
| Record (hold) | **Right Ctrl** |
| Type the result | Release the record key |
| Quit | **Esc** |

The first run downloads the Whisper model (a few minutes, one time). After that it's fully offline.

---

## Configuration

All settings live in the `CONFIG` block at the top of `dictate.py`.

| Setting | Default | Notes |
| --- | --- | --- |
| `RECORD_KEY` | `ctrl_r` | Any `pynput` key. |
| `WHISPER_MODEL` | `"small"` | `tiny` → `large-v3`. Bigger = more accurate, slower. |
| `WHISPER_DEVICE` | `"cpu"` | Set `"cuda"` for an NVIDIA GPU. |
| `WHISPER_COMPUTE` | `"int8"` | Use `"float16"` with `cuda`. |
| `LANGUAGE` | `None` | `None` auto-detects. Force with `"en"`, `"hi"`, etc. |
| `USE_LLM` | `False` | `True` enables Ollama cleanup. |
| `OLLAMA_MODEL` | `"llama3.2"` | Any model you've pulled. |

### Enabling LLM cleanup

```bash
# 1. Install Ollama from https://ollama.com
# 2. Pull a small, fast model
ollama pull llama3.2
# 3. In dictate.py, set:  USE_LLM = True
```

If Ollama isn't running when you dictate, the tool falls back to raw text — it won't crash.

---

## Tips

- **Accuracy vs. speed**: `small` is a good laptop default. Use `medium` or `large-v3` for tougher audio.
- **Multilingual**: leave `LANGUAGE = None` to mix languages (e.g. Hindi + English), or force a single language for best accuracy.
- **GPU**: `WHISPER_DEVICE = "cuda"` + `WHISPER_COMPUTE = "float16"` is dramatically faster.

---

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Nothing gets typed (macOS) | Grant **Accessibility** permission to your terminal/IDE. |
| `PortAudioError` / no mic | Install PortAudio (Linux) or check OS mic permissions. |
| First run hangs | It's downloading the model — give it a few minutes. |
| Transcription is slow | Use a smaller model, or switch to GPU. |
| LLM cleanup ignored | Confirm Ollama is running and `USE_LLM = True`. |

---

## Privacy

Audio never leaves your machine. Whisper runs locally, and the optional LLM runs locally via Ollama. There are no network calls except the one-time model download.

---

## License

MIT — do whatever you like. See `LICENSE`.