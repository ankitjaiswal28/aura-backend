# Core Voice Loop (Sprint 2, backend) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `WS /voice` takes a recording and streams back the transcript, the reply and spoken sentences.

**Architecture:** Speech services wrap the existing Whisper and Piper code. A small model interface has one file each for Claude, OpenAI and Gemini. `voice_turn` runs one turn as a stream of events; the route only moves those events over the WebSocket.

**Tech Stack:** Python 3.13, FastAPI 0.168, faster-whisper 1.2.1, piper-tts 1.9.2, `anthropic`, `openai`, `google-genai`, pytest.

**Spec:** `docs/superpowers/specs/2026-12-25-core-voice-loop-design.md`

The mobile app is a separate plan, written in the mobile project.

## Global Constraints

- `LLM_PROVIDER` is `claude` (default), `openai` or `gemini`; `LLM_MODEL` defaults to `claude-haiku-5-5` (required for the other two providers).
- Only the chosen provider's key is needed. No automatic switching between providers.
- Hindi voice `hi_IN-pratham-medium`; English voice `en_US-ryan-medium`.
- Recording: one binary message, at most 60 seconds or 5 MB (5 * 1024 * 1024 bytes).
- History: last 20 turns, per connection, text only, nothing saved. Only complete replies are added.
- Log stages and timings, never what was said.
- The server listens on this laptop only. No database use.
- Tests never call a paid API or load a real Whisper model.
- No pytest-asyncio: async tests use `asyncio.run`.
- Commit messages have no `Co-Authored-By` line.

## Review Focus

1. Phone disconnects mid-turn: the model stream is closed, nothing is added to history, no traceback (Task 7).
2. Hindi sentences ending in `।`, a reply with no final punctuation, and `3.5`: all spoken, numbers not split (Task 6).
3. A text message instead of audio: `bad_audio`, connection stays open (Task 7).
4. Empty reply from the provider: `llm_failed`, not a silent `done` (Task 6).
5. A second recording sent during a turn: handled after the first, not interleaved (Task 7).

---

### Task 1: Speech-to-text service

**Files:** Create `app/services/stt_service.py`, `tests/test_stt_service.py`. Modify `scripts/transcribe.py`.

**Interfaces — Produces:**
- `MIXED_PROMPT: str`, `DEFAULT_MODEL = "large-v3-turbo"`, `load_model(name: str)`, `speech_options() -> dict` (moved unchanged from the script)
- `class BadAudio(Exception)`
- `transcribe_bytes(model, audio: bytes) -> str` (empty string when no speech)

- [ ] **Step 1: Write the failing tests**

```python
import io, wave
from types import SimpleNamespace
import pytest
from app.services import stt_service

def wav(seconds):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(16000)
        f.writeframes(b"\x00\x00" * int(16000 * seconds))
    return buf.getvalue()

class Model:
    def __init__(self, *texts): self.texts = texts
    def transcribe(self, audio, **options):
        return iter([SimpleNamespace(text=t) for t in self.texts]), None

def test_joins_segments():
    assert stt_service.transcribe_bytes(Model(" नमस्ते ", " AURA "), wav(1)) == "नमस्ते AURA"

def test_silence_gives_empty_text():
    assert stt_service.transcribe_bytes(Model(), wav(1)) == ""

@pytest.mark.parametrize("audio", [b"", b"not audio", wav(61), b"x" * (5 * 1024 * 1024 + 1)])
def test_bad_recordings_are_refused(audio):
    with pytest.raises(stt_service.BadAudio):
        stt_service.transcribe_bytes(Model("x"), audio)
```

- [ ] **Step 2:** `venv\Scripts\python -m pytest tests/test_stt_service.py -q` — FAIL (no module).
- [ ] **Step 3:** Implement. Check size first, then `faster_whisper.audio.decode_audio(io.BytesIO(audio))` (any exception becomes `BadAudio`), reject more than `60 * 16000` samples, and pass the decoded array to `model.transcribe(samples, **speech_options())`. In `scripts/transcribe.py`, put the repo root on `sys.path` and import the four moved names.
- [ ] **Step 4:** `venv\Scripts\python -m pytest -q` — all pass, including the untouched `tests/test_transcribe.py`. Then `venv\Scripts\python scripts\transcribe.py --help` exits 0.
- [ ] **Step 5:** `git add app/services/stt_service.py tests/test_stt_service.py scripts/transcribe.py` and commit `feat: add speech-to-text service`.

### Task 2: Text-to-speech service and the Pratham voice

**Files:** Create `app/services/tts_service.py`, `tests/test_tts_service.py`. Modify `scripts/speak.py`, `tests/test_speak.py`, `.env.example`, `README.md`.

**Interfaces — Produces:**
- `VOICES_DIR`, `DEFAULT_VOICE`, `DEFAULT_HINDI_VOICE = "hi_IN-pratham-medium"`, `voice_for(text: str) -> str` (reads `PIPER_VOICE` / `PIPER_VOICE_HI`)
- `class Speaker: __init__(self, load=load_voice, voices_dir=VOICES_DIR)`; `synthesize(self, text: str) -> bytes` (WAV; each voice loaded once)

- [ ] **Step 1: Write the failing tests**

```python
from app.services import tts_service

class Voice:
    def synthesize_wav(self, text, f):
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(22050); f.writeframes(b"\x00\x00")

def test_picks_voice_by_script(monkeypatch):
    monkeypatch.delenv("PIPER_VOICE", raising=False); monkeypatch.delenv("PIPER_VOICE_HI", raising=False)
    assert tts_service.voice_for("कल meeting है") == "hi_IN-pratham-medium"
    assert tts_service.voice_for("Hello") == "en_US-ryan-medium"

def test_returns_wav_and_loads_each_voice_once(tmp_path):
    loaded = []
    speaker = tts_service.Speaker(load=lambda p: loaded.append(p.name) or Voice(), voices_dir=tmp_path)
    assert speaker.synthesize("Hi")[:4] == b"RIFF"
    speaker.synthesize("Bye")
    assert loaded == ["en_US-ryan-medium.onnx"]
```

Also in `tests/test_speak.py`, replace `hi_IN-priyamvada-medium` with `hi_IN-pratham-medium`.

- [ ] **Step 2:** `venv\Scripts\python -m pytest tests/test_tts_service.py tests/test_speak.py -q` — FAIL.
- [ ] **Step 3:** Implement; `speak.py` imports the constants, `load_voice` and the Devanagari rule from the service (repo root on `sys.path`, as in Task 1). Set `PIPER_VOICE_HI=hi_IN-pratham-medium` in `.env.example`; keep the CC BY-NC-SA 4.0 note in both files.
- [ ] **Step 4:** `venv\Scripts\python -m pytest -q` — all pass.
- [ ] **Step 5:** Commit `feat: add text-to-speech service with the Pratham voice`.

### Task 3: Model interface, settings, system prompt and Claude

**Files:** Create `app/services/llm/__init__.py`, `base.py`, `prompt.py`, `claude.py`, `tests/test_llm_claude.py`, `tests/test_llm_settings.py`. Modify `requirements.txt` (`anthropic>=2.25,<3`), `.env.example`.

**Interfaces — Produces:**

```python
# base.py
class Outcome(Enum): COMPLETE = "complete"; CUT_OFF = "cut_off"; REFUSED = "refused"
class LLMError(Exception): ...            # the "failed" outcome
class LLM(Protocol):
    def stream_reply(self, system: str, messages: list[dict]) -> AsyncIterator[str | Outcome]: ...
    # messages: [{"role": "user" | "assistant", "content": str}]
    # yields text pieces, then exactly one Outcome
# __init__.py
def create_llm(env: Mapping[str, str]) -> LLM   # raises ValueError naming the bad or missing setting
# prompt.py
SYSTEM_PROMPT: str
```

- [ ] **Step 1: Write the failing tests**

```python
# test_llm_settings.py
import pytest
from app.services.llm import create_llm
from app.services.llm.claude import ClaudeLLM

def test_default_is_claude_haiku():
    llm = create_llm({"ANTHROPIC_API_KEY": "k"})
    assert isinstance(llm, ClaudeLLM) and llm.model == "claude-haiku-5-5"

@pytest.mark.parametrize("env, word", [
    ({}, "ANTHROPIC_API_KEY"),
    ({"ANTHROPIC_API_KEY": "your-api-key-here"}, "ANTHROPIC_API_KEY"),
    ({"LLM_PROVIDER": "llama"}, "LLM_PROVIDER"),
    ({"LLM_PROVIDER": "openai", "OPENAI_API_KEY": "k"}, "LLM_MODEL"),
])
def test_bad_settings_are_named(env, word):
    with pytest.raises(ValueError, match=word):
        create_llm(env)
```

`test_llm_claude.py` passes a fake client to `ClaudeLLM(api_key, model, client=fake)`; the fake records the call and returns an async context manager with `text_stream` and `get_final_message()` (`stop_reason`). Tests:
- `test_streams_text_then_complete`: output is `["Hel", "lo", Outcome.COMPLETE]`; call has `system`, `messages`, `model`, `output_config == {"effort": "low"}`, `max_tokens == 4000`, no `fallbacks`.
- `test_stop_reasons`: `max_tokens` → `CUT_OFF`; `refusal` → `REFUSED`.
- `test_sdk_errors_become_llm_error`: fake raises `anthropic.APIConnectionError(request=None)` → `LLMError`.
- `test_bigger_models_ask_for_fallback`: for `claude-sonnet-5-6` and `claude-opus-5-6`, `client.beta.messages.stream` is used with `betas=["server-side-fallback-2026-07-01"]`, `fallbacks="default"`.

- [ ] **Step 2:** `venv\Scripts\python -m pytest tests/test_llm_settings.py tests/test_llm_claude.py -q` — FAIL.
- [ ] **Step 3:** Implement with `AsyncAnthropic(api_key=..., timeout=60)` and `messages.stream`. Catch `anthropic.APIError`. `create_llm` imports each provider inside its branch. `SYSTEM_PROMPT` is exactly:

```text
You are AURA, Ankit's personal assistant. You are male and friendly.
Answer in the language Ankit spoke. When he mixes Hindi and English, do the same. Write Hindi words in Devanagari and English words in Latin letters.
Your replies are spoken aloud: use short, plain sentences with no markdown, lists or emoji.
Give your honest view, and disagree when there is reason to.
You cannot perform actions yet, such as setting reminders or sending messages. Say so; never claim you did something.
His words reach you through speech recognition. If they make no sense, ask him to say it again.
```

- [ ] **Step 4:** Run the two files — PASS. Add `LLM_PROVIDER`, `LLM_MODEL`, `OPENAI_API_KEY`, `GEMINI_API_KEY` to `.env.example` with a note that Gemini needs a paid key (free-tier content is used to improve Google's products).
- [ ] **Step 5:** `venv\Scripts\python -m pip install -r requirements.txt`, run all tests, commit `feat: add model interface and Claude provider`.

### Task 4: OpenAI provider

**Files:** Create `app/services/llm/openai_llm.py`, `tests/test_llm_openai.py`. Modify `requirements.txt` (`openai>=3,<4`), `llm/__init__.py`.

**Interfaces — Consumes:** `Outcome`, `LLMError`. **Produces:** `OpenAILLM(api_key: str, model: str, client=None)`.

- [ ] **Step 1:** Install, then confirm the event names in the installed package (`openai.types.responses`): text delta `response.output_text.delta`, refusal `response.refusal.delta`, `response.completed`, `response.incomplete`, `response.failed`, `error`. If any differs, use the installed one in the tests.
- [ ] **Step 2: Write the failing tests.** Fake `client.responses.create` returns an async iterator of `SimpleNamespace(type=..., delta=...)`:
  - `test_streams_text_then_complete`: `["Hel", "lo", Outcome.COMPLETE]`; call has `instructions=system`, `input=messages`, `stream=True`, `store=False`, `max_output_tokens=4000`.
  - `test_outcomes`: `response.incomplete` → `CUT_OFF`; any refusal delta → `REFUSED`.
  - `test_failures`: `response.failed`, `error`, a stream ending with no final event, and `openai.APIConnectionError(request=None)` → `LLMError`.
  - `test_settings_pick_openai`: `create_llm({"LLM_PROVIDER": "openai", "OPENAI_API_KEY": "k", "LLM_MODEL": "gpt-6-luna"})` is an `OpenAILLM`.
- [ ] **Step 3:** Run — FAIL. Implement with `AsyncOpenAI(api_key=..., timeout=60)`; catch `openai.APIError`. Run — PASS.
- [ ] **Step 4:** Commit `feat: add OpenAI provider`.

### Task 5: Gemini provider

**Files:** Create `app/services/llm/gemini.py`, `tests/test_llm_gemini.py`. Modify `requirements.txt` (`google-genai>=3,<4`), `llm/__init__.py`.

**Interfaces — Consumes:** `Outcome`, `LLMError`. **Produces:** `GeminiLLM(api_key: str, model: str, client=None)`.

- [ ] **Step 1:** Install, then confirm in the installed package: `client.aio.models.generate_content_stream`, `types.GenerateContentConfig(system_instruction=, max_output_tokens=)`, `chunk.text`, `chunk.candidates[0].finish_reason`, `chunk.prompt_feedback.block_reason`, `google.genai.errors.APIError`, and that dependencies still resolve (`pip check`). These were not confirmed from the docs.
- [ ] **Step 2: Write the failing tests** with a fake client:
  - `test_streams_text_then_complete`: `["Hel", "lo", Outcome.COMPLETE]`; history roles are sent as `user` and `model`; config carries the system prompt and `max_output_tokens=4000`.
  - `test_outcomes`: finish reason `MAX_TOKENS` → `CUT_OFF`; `SAFETY` or a prompt `block_reason` → `REFUSED`.
  - `test_failures`: a stream with no finish reason, `errors.APIError` and `httpx2.ConnectError` → `LLMError`.
  - `test_settings_pick_gemini`: `create_llm` with `LLM_PROVIDER=gemini`, `GEMINI_API_KEY`, `LLM_MODEL=gemini-3.5-flash-lite` is a `GeminiLLM`.
- [ ] **Step 3:** Run — FAIL. Implement; run — PASS.
- [ ] **Step 4:** Commit `feat: add Gemini provider`.

### Task 6: One voice turn

**Files:** Create `app/services/voice_turn.py`, `tests/test_voice_turn.py`.

**Interfaces — Consumes:** `stt_service.BadAudio`, `LLM`, `Outcome`, `LLMError`, `SYSTEM_PROMPT`.
**Produces:**

```python
def split_sentences(buffer: str) -> tuple[list[str], str]   # finished sentences, remainder
@dataclass
class VoiceServices: transcribe: Callable[[bytes], str]; synthesize: Callable[[str], bytes]; llm: LLM
async def run_turn(services: VoiceServices, history: list[dict], audio: bytes) -> AsyncIterator[dict | bytes]
# yields the spec's JSON messages; each {"type":"audio","seq":n} is followed by WAV bytes.
# Appends the user and assistant entries to history only after a complete turn; keeps 40 entries.
```

Blocking calls run through `asyncio.to_thread`, with one module lock around `transcribe`.

- [ ] **Step 1: Write the failing tests** with fakes for the three services (collect with `asyncio.run`):

```python
def test_splits_on_english_and_hindi_endings():
    assert split_sentences("ठीक है। Meeting 3.5 बजे है? And") == (["ठीक है।", "Meeting 3.5 बजे है?"], "And")
```

  - `test_message_order`: types are `status, transcript, reply_delta…, audio, <bytes>, …, done`; `seq` starts at 1; a last sentence with no punctuation is still spoken; `\n` also ends a sentence.
  - `test_history`: follow-up turn sends the earlier pair to the model; after 25 turns history has 40 entries.
  - `test_errors` (parametrized): `BadAudio` → `bad_audio`; empty transcript → `no_speech`; `LLMError` → `llm_failed`; no text and `COMPLETE` → `llm_failed`; `CUT_OFF` → `reply_cut_off`; `REFUSED` → `reply_refused`. Each error ends the turn with no `done` and leaves history unchanged.
  - `test_tts_failure_keeps_text`: one `tts_failed`, later `reply_delta`s still arrive, then `done`.

`reply_cut_off` and `reply_refused` are added to the spec's error table in Task 7.

- [ ] **Step 2:** `venv\Scripts\python -m pytest tests/test_voice_turn.py -q` — FAIL.
- [ ] **Step 3:** Implement. A sentence ends at `. ? ! ।` followed by whitespace, or at a newline. Error messages are one plain sentence each; never include the exception text. Log stage names and seconds only.
- [ ] **Step 4:** Run — PASS. Commit `feat: add voice turn pipeline`.

### Task 7: WebSocket route and startup

**Files:** Create `app/routes/voice.py`, `tests/test_voice_route.py`. Modify `main.py`, `.env.example`, `requirements-dev.txt` (`httpx2`), `README.md`, `PRD.md`, `ARCHITECTURE.md`, the spec (two new error codes).

**Interfaces — Consumes:** `VoiceServices`, `run_turn`, `create_llm`, `Speaker`, `stt_service`.
**Produces:** `router` with `WS /voice`; services live in `app.state.voice`, built in a FastAPI lifespan.

- [ ] **Step 1: Write the failing tests** with `TestClient(app)` (no `with`, so no model loads) and fake `app.state.voice`:
  - `test_full_turn_over_websocket`
  - `test_origin`: no `Origin`, `http://10.0.2.2:11023` and `http://localhost:11023` connect; `http://evil.example` is closed with code 1008.
  - `test_text_message_is_bad_audio`, and the next recording on the same connection still works.
  - `test_two_recordings_are_answered_in_order`
  - `test_disconnect_mid_turn`: a fake model records that its generator was closed; history is unchanged; no exception escapes.
- [ ] **Step 2:** Run — FAIL.
- [ ] **Step 3:** Implement. Allowed origins come from `VOICE_ORIGINS` (default the two above). Handle one message at a time. Close the `run_turn` generator with `contextlib.aclosing`. The lifespan builds `create_llm(os.environ)` first (so a bad setting fails fast), then loads Whisper.
- [ ] **Step 4:** Run all tests — PASS.
- [ ] **Step 5:** Docs: README (the endpoint and how to switch provider), PRD and ARCHITECTURE (reply model is Claude by default, OpenAI or Gemini by setting). Commit `feat: add WS /voice endpoint`.

### Task 8: Real run and timing

**Files:** Create `scripts/voice_client.py`. Modify `SPRINT_STATUS.md`.

- [ ] **Step 1:** Write `scripts/voice_client.py <audio file>`: connects to `ws://localhost:11023/voice` with the `websockets` package (installed with `uvicorn[standard]`), sends the file, prints each message with seconds since sending, saves the WAVs under `samples/`.
- [ ] **Step 2:** This makes a small paid call. Confirm the Claude account has credit, start `scripts\run.bat`, make a clip with `scripts\speak.py`, then run the client on it. Expected: `transcript`, `reply_delta`, `audio`, `done`.
- [ ] **Step 3:** Record in the report the seconds to transcript, first text and first audio.
- [ ] **Step 4:** Only if Step 2 passed, tick "STT→Claude→TTS loop" and "System prompt" in `SPRINT_STATUS.md` and copy the file to the web and both mobile folders. Commit `chore: add voice test client`.

The sprint's "Done when" also needs the mobile app and a check on the emulator.
