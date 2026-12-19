# OVARO LITE AI — Setup (Termux / Android)

This document describes a minimal local setup for the current repository state.
It does **not** download or include model/voice assets.

## Target / environment
- Primary target: Android (Termux), ARM64, 4 GB RAM (e.g. Redmi A4 5G).
- Offline-first: core local development should not require paid APIs or cloud services.

## Prerequisites
- Python 3 (Termux: `pkg install python`)
- Git (for repo management)
- Optional (for TTS playback on-device): Termux:API app + `pkg install termux-api`
  (`termux-media-player` is used by `speech/tts.py`)

## Python dependencies (minimal)
From the repo root:

```sh
python -m venv .venv        # optional
. .venv/bin/activate        # optional
pip install --upgrade pip
pip install -r requirements.txt
```

Notes:
- `onnxruntime` availability/wheel name can vary on Android/Termux architectures.
  If installation fails, use a compatible ONNX Runtime build for your platform.
- No paid services are required.

## Model / voice assets (NOT included)
The TTS engine (`speech/tts.py`) expects local Kokoro assets at:
- `models/kokoro/model_quantized.onnx` (gitignored; not tracked)
- `models/kokoro/voices/am_michael.bin` (gitignored; not tracked)
- `models/kokoro/config_pinned.json` (tracked)
- `models/kokoro/phonemizer/misaki-en_us-g2p.json` (tracked)

You must provide model/voice assets yourself, with proper licensing/provenance.
Do **not** commit model binaries or unlicensed assets. This repo does not include
download commands for model assets.

## Run (current prototype)
Text-only CLI prototype (no TTS/STT/Android actions wired):

```sh
python main.py
```

Then type `Hey Ovaro` to wake, `sleep` to sleep, `exit` to close.

## Run tests
```sh
python -m unittest discover -s tests -p "test_*.py"
```

## TTS (standalone module)
`speech/tts.py` is a standalone Kokoro ONNX TTS module (not integrated into `main.py`).
It requires the local model/voice assets above and (for playback) Termux:API.
Generated WAV files are written under `speech/generated/` (gitignored).

## Local-state notes
- `__pycache__/`, generated audio (`*.wav`), model binaries (`*.onnx/*.bin`), and
  `.install_temp/` are gitignored.
- Do not delete or overwrite existing local work/artifacts unless intentionally reviewed.
