# Standalone Whisper STT Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** a standalone script that transcribes an audio file locally with Whisper.

**Architecture:** one script, `scripts/transcribe.py`, with the model loader injectable so tests need no model download.

**Tech Stack:** Python 3.13, faster-whisper, pytest.

**Spec:** `docs/superpowers/specs/2026-12-22-whisper-standalone-design.md`

## Global Constraints
- Use the repo `venv`. CPU, `compute_type="int8"`, default model `small`, `vad_filter=True`.
- No commit unless Ankit asks. No Piper.

## Review Focus
- Hindi text when output is redirected on Windows (cp1252): must print, not crash.
- Wrong path: clear message, exit 2, model not loaded.
- Silent recording: says no speech was detected.
- Corrupt or non-audio file: clear message, exit 1, no traceback.
- Long recording: lines appear as they are produced, not at the end.

## Task 1: script and tests
**Files:** create `scripts/transcribe.py`, `tests/test_transcribe.py`, `requirements-dev.txt`; modify `requirements.txt`.

**Interfaces:** `load_model(name: str)`, `main(argv: list[str] | None = None, load=load_model) -> int`.

- [ ] Add dependencies and install into `venv`
- [ ] Write failing tests covering output format and each Review Focus line; run `venv\Scripts\python -m pytest tests -v`, expect FAIL
- [ ] Implement; rerun, expect PASS

## Task 2: real run
- [ ] Smoke test with synthesized speech (downloads the model)
- [ ] Transcribe Ankit's recording and show the output
- [ ] Tick the Whisper box in `SPRINT_STATUS.md`; remind Ankit to copy it to the sibling repos
