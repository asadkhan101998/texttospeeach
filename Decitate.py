#!/usr/bin/env python3
"""
Voice dictation — speak, and it types into whatever app is focused.

Pipeline: microphone -> faster-whisper (local STT) -> [optional local
LLM cleanup via Ollama] -> typed into the currently focused window.

HOW TO USE
  * HOLD the record key (default: RIGHT CTRL) and speak.
  * RELEASE it -> the audio is transcribed and typed at your cursor.
  * Press ESC to quit.

SETUP
  pip install faster-whisper sounddevice numpy pynput requests
  Linux also needs:  sudo apt install portaudio19-dev
  macOS: grant your terminal/IDE "Microphone" AND "Accessibility"
         permissions in System Settings > Privacy & Security.

  OPTIONAL LLM cleanup:
     1. Install Ollama:  https://ollama.com
     2. ollama pull llama3.2
     3. Set USE_LLM = True below.
"""

import sys
import threading

import numpy as np
import sounddevice as sd
import requests
from pynput import keyboard
from faster_whisper import WhisperModel

# ----------------------------- CONFIG --------------------------------
RECORD_KEY   = keyboard.Key.ctrl_r      # hold this to record
QUIT_KEY     = keyboard.Key.esc

SAMPLE_RATE  = 16000                     # Whisper expects 16 kHz mono
CHANNELS     = 1

WHISPER_MODEL   = "small"     # tiny / base / small / medium / large-v3
WHISPER_DEVICE  = "cpu"       # "cuda" if you have an NVIDIA GPU
WHISPER_COMPUTE = "int8"      # "float16" with cuda
LANGUAGE        = None        # None = auto-detect; "en", "hi", etc. to force

USE_LLM      = False                     # flip True once Ollama is set up
OLLAMA_URL   = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2"

CLEANUP_PROMPT = (
    "You are a transcription cleaner. Fix punctuation, capitalization and "
    "obvious speech-to-text errors. Remove filler words (um, uh) and false "
    "starts. Do NOT add, summarize, translate or change the meaning. "
    "Return ONLY the cleaned text, nothing else.\n\nTranscript:\n"
)
# ---------------------------------------------------------------------

print("Loading Whisper model (first run downloads it, ~minutes)...")
model = WhisperModel(WHISPER_MODEL, device=WHISPER_DEVICE, compute_type=WHISPER_COMPUTE)
kb = keyboard.Controller()

_recording = False
_frames = []
_lock = threading.Lock()


def _audio_callback(indata, frames, time_info, status):
    if status:
        print(status, file=sys.stderr)
    if _recording:
        with _lock:
            _frames.append(indata.copy())


stream = sd.InputStream(
    samplerate=SAMPLE_RATE,
    channels=CHANNELS,
    dtype="float32",
    callback=_audio_callback,
)
stream.start()


def transcribe(audio: np.ndarray) -> str:
    segments, _ = model.transcribe(audio, language=LANGUAGE, vad_filter=True)
    return " ".join(seg.text.strip() for seg in segments).strip()


def llm_cleanup(text: str) -> str:
    if not USE_LLM or not text:
        return text
    try:
        resp = requests.post(
            OLLAMA_URL,
            json={"model": OLLAMA_MODEL, "prompt": CLEANUP_PROMPT + text, "stream": False},
            timeout=30,
        )
        resp.raise_for_status()
        cleaned = resp.json().get("response", "").strip()
        return cleaned or text
    except Exception as e:
        print(f"[LLM unavailable, using raw text: {e}]", file=sys.stderr)
        return text


def process_and_type():
    global _frames
    with _lock:
        if not _frames:
            return
        audio = np.concatenate(_frames, axis=0).flatten()
        _frames = []

    if len(audio) < SAMPLE_RATE * 0.3:      # ignore <0.3s blips
        return

    print("Transcribing...")
    text = transcribe(audio)
    if not text:
        print("(nothing recognized)")
        return

    text = llm_cleanup(text)
    print(f"-> {text}")
    kb.type(text + " ")


def on_press(key):
    global _recording
    if key == RECORD_KEY and not _recording:
        with _lock:
            _frames.clear()
        _recording = True
        print("Recording... (release key to type)")


def on_release(key):
    global _recording
    if key == RECORD_KEY and _recording:
        _recording = False
        threading.Thread(target=process_and_type, daemon=True).start()
    elif key == QUIT_KEY:
        print("\nBye.")
        stream.stop()
        stream.close()
        return False


if __name__ == "__main__":
    print("\nReady. Hold RIGHT CTRL and speak. Press ESC to quit.\n")
    with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
        listener.join()