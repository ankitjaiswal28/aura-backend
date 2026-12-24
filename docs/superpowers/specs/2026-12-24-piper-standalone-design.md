# Standalone Piper TTS — design

**Status:** approved by Ankit, 2026-12-24 (chose the Ryan voice after listening to samples)

**Intent:** prove that local Piper speaks text on this laptop (Sprint 1, R0).

**Goals:** `scripts/speak.py "text" [--voice name] [--out file.wav]` saves the speech as a WAV file (`output.wav` by default). `--download` fetches the voice.

**Non-goals:** voice cloning, API endpoint, `tts_service.py`, playback, switching voice by language.

**Constraints:** Windows 11, `venv` (Python 3.13), CPU only. Text stays on this machine.

**Approaches**
- **`piper-tts` Python package (picked):** maintained, installs from `requirements.txt`, same pattern as Whisper.
- `piper.exe` download: archived project, separate setup, not a `requirements.txt` dependency.

**Decisions:** default voice `en_US-ryan-medium`, set by `PIPER_VOICE`; voices live in `models/piper/` (gitignored); `setup.bat` downloads the voice.

**Known limits:** an English voice reads Hindi badly. `piper-tts` is GPL-3.0.

**Done:** Ankit has listened to the script's output; then the Piper boxes are ticked.
