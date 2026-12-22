# Standalone Whisper STT — design

**Status:** approved by Ankit, 2026-12-22 ("yes, go ahead with small")

**Intent:** prove that local Whisper transcribes real audio on this laptop (Sprint 1, R0). It does not decide whether STT finally runs on the device or the backend (PRD section 9, question 2).

**Goals:** `scripts/transcribe.py <audio> [--model small]` prints timestamped lines as they are transcribed, then the detected language, audio length, time taken and full text. Handles short clips and 10–40 minute recordings.

**Non-goals:** API endpoint, `stt_service.py`, speaker identification, minutes, storage, Piper.

**Constraints:** Windows 11, `venv` (Python 3.13), CPU only (no NVIDIA GPU), no ffmpeg. Audio stays on this machine.

**Approaches**
- **faster-whisper (picked):** fast on CPU with int8, decodes m4a/mp3/wav itself.
- openai-whisper: needs PyTorch and ffmpeg, slower on CPU.
- whisper.cpp bindings: needs 16 kHz WAV input.

**Decisions:** model `small` (multilingual), `int8`, silence skipped (VAD filter), language auto-detected. `faster-whisper` goes in `requirements.txt`; `pytest` in `requirements-dev.txt`.

**Done:** a real recording by Ankit is transcribed and the output shown; then the Whisper box is ticked.
