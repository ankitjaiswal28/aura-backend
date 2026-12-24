# Standalone Piper TTS Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** `scripts/speak.py` turns text into a WAV file with a local Piper voice.

**Architecture:** One script, same shape as `scripts/transcribe.py`; model loading and downloading are passed into `main` so tests can fake them.

**Tech Stack:** Python 3.13, `piper-tts` 1.9.x (imports as `piper_tts`), pytest.

**Spec:** `docs/superpowers/specs/2026-12-24-piper-standalone-design.md`

## Global Constraints

- Default voice `en_US-ryan-medium`, overridden by `PIPER_VOICE`, then `--voice`.
- Voices live in `models/piper/` (gitignored). CPU only. Default output `output.wav`.
- Commit only when Ankit asks; no Co-Authored-By line.

## Review Focus

- Voice not downloaded: says to run `--download`, no traceback.
- Blank text: rejected.
- Synthesis fails midway: an existing output file is left as it was.
- Output folder does not exist: it is created.
- Download fails (offline, wrong voice name): message, exit 1.

---

### Task 1: speak.py

**Files:** Create `scripts/speak.py`, `tests/test_speak.py`

**Interfaces:** `main(argv=None, load=load_voice, download=download_voice) -> int`; `load_voice(model_path: Path)`; `download_voice(name: str, folder: Path) -> None`; `VOICES_DIR: Path`.

- [ ] Write `tests/test_speak.py` covering the behaviour and Review Focus above
- [ ] Run `venv\Scripts\python -m pytest tests/test_speak.py`; expect failure (no `speak` module)
- [ ] Implement `scripts/speak.py`; tests pass

### Task 2: setup

**Files:** Modify `requirements.txt` (`piper-tts`), `.env.example` (`PIPER_VOICE`), `scripts/setup.bat` (step 6: `speak.py --download`), `.gitignore` (`models/`, `output.wav`)

- [ ] Edit, run `scripts\setup.bat`, then the full test suite (all pass, including the real-voice test)

### Task 3: check by ear, then tick

- [ ] Ankit listens to the script's output
- [ ] Tick the Piper boxes in `SPRINT_STATUS.md` and `PRD.md`
