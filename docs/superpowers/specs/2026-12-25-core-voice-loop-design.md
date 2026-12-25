# Sprint 2 design: core voice loop

**Date:** 2026-12-25
**Status:** Main decisions approved by Ankit. Points marked *(my call)* are awaiting review.

## Intent

Hold a button on the phone, speak in Hindi and English, and AURA answers aloud.
Seeing progress matters: a silent screen looks like a failure.

## Goals

- Push-to-talk voice turn: recording in, transcript, reply text and reply audio out.
- Progress shown at every stage, with a clear error when something fails.
- Follow-up questions work within the current conversation.

## Not in this sprint

- Continuous listening, actions (tasks, reminders), the command router.
- Saving conversation history in the database (Sprint 5–6).
- Use from a physical phone or over a network. The emulator only.
- A speed target. We measure and report the delay.

## Approaches

**Where speech is converted**
- **Backend, local Whisper and Piper (chosen):** reuses working code, no speech cost, audio stays on the laptop. Slow today.
- Android speech on the phone: likely faster, Hindi accuracy untested, audio may go to Google.
- Online speech service: costs money, audio leaves the devices.

**How the answer reaches the phone**
- One request, one response: simplest, but nothing shows until everything is ready.
- Three separate requests: transcript shows sooner, more work in the app.
- **Streaming over a WebSocket (chosen):** shows progress and speaks sentence by sentence. More work on both sides. It does not make transcription faster.

## Decisions

| Topic | Decision |
|---|---|
| Speech | On the backend, local Whisper and Piper |
| Memory | Current conversation only, nothing saved |
| Delivery | Streaming over a WebSocket |
| Language | Reply in the language the user spoke; Hindi words in Devanagari, English words in Latin letters |
| Voice | Male and friendly. Hindi voice: `hi_IN-pratham-medium` (chosen from samples; CC BY-NC-SA 4.0, personal non-commercial use only) |

## Backend

### Endpoint: `WS /voice`

One connection is one conversation. One turn at a time.

Phone sends the whole recording as one binary message (m4a or wav, at most 60 seconds or 5 MB) *(my call)*.

Backend sends, in order:

| Message | Meaning |
|---|---|
| `{"type":"status","stage":"transcribing"}` | Recording received |
| `{"type":"transcript","text":…}` | What the user said |
| `{"type":"reply_delta","text":…}` | Next piece of the reply |
| `{"type":"audio","seq":n}` then a binary WAV | One sentence, spoken |
| `{"type":"done"}` | Turn finished |
| `{"type":"error","code":…,"message":…}` | Turn failed; the connection stays open |

### Parts

- `app/routes/voice.py`: the WebSocket, message order, limits.
- `app/services/stt_service.py`: Whisper, loaded once at startup. Takes over the settings now in `scripts/transcribe.py`, which imports them back.
- `app/services/tts_service.py`: Piper voices, loaded once. Voice chosen by script, as `scripts/speak.py` does now.
- `app/services/claude_client.py`: model, system prompt, API key, streaming.

Speech work runs off the event loop so messages keep flowing. Audio is handled in memory or in a temp file deleted after the turn.

### Claude *(my calls)*

- Model from `CLAUDE_MODEL` in `.env`, default `claude-opus-5-6`, effort `low` to keep replies quick. It costs $4 per million input tokens and $20 per million output tokens. `claude-sonnet-5-6` is half the price. This model requires 30-day data retention on the API account.
- Server-side refusal fallback on (`fallbacks="default"`, beta `server-side-fallback-2026-07-01`).
- History: text of the last 20 turns, kept in memory for the connection. A failed turn is not added.
- A reply that ends in `refusal` or `max_tokens` is reported to the user, not passed off as complete.

### System prompt

It says:

- You are AURA, Ankit's personal assistant, male and friendly.
- Answer in the language the user spoke. Write Hindi words in Devanagari and English words in Latin letters.
- Replies are spoken: short, plain sentences, no markdown, lists or emoji.
- Give an honest view and disagree when there is reason to.
- You cannot perform actions yet. Say so instead of claiming to have done something.
- The text comes from speech recognition. If it makes no sense, ask again.

### Safety

- No authentication in this sprint, so the server must listen on this laptop only.
- CORS does not cover WebSockets. Reject any `Origin` not on an allow list, so a web page open in a browser cannot spend API credit. Check what Origin the React Native app sends and allow it.
- Log stages and timings, not what was said *(my call)*.

### Errors

| Case | `code` |
|---|---|
| Recording too long, too large or unreadable | `bad_audio` |
| No speech found | `no_speech` |
| Claude unreachable, rate limited or key rejected | `claude_failed` |
| Voice output fails (the reply text still arrives) | `tts_failed` |

## Mobile (built in the mobile project)

- Push-to-talk button, chat screen, sentence-by-sentence playback in order.
- Show "सुन रहा हूँ…", then the transcript, then the growing reply.
- Show an error if no message arrives for 60 seconds *(my call)*.
- Recording and playback libraries are chosen there.

## Testing

- pytest with fake speech and Claude services: message order, limits, each error, history, Origin check.
- One real run on the laptop with a recorded clip, then on the emulator, with the time for each stage written down.

## Done when

A Hindi-English question asked on the emulator shows the transcript and reply and is spoken in the chosen male voice, and a follow-up question uses the earlier one.

## Open

- Nothing. Implementation sets `PIPER_VOICE_HI` and the default in `speak.py` to the chosen voice.
