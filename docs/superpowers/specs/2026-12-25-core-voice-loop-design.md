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
- Switch the reply model between Claude, OpenAI and Gemini by changing settings, with no code change.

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
| Reply model | Start with `claude-haiku-5-5`; Claude, OpenAI and Gemini all supported |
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
- `app/services/llm/`: one interface (system prompt and messages in, streamed text and an outcome out), with one file each for Claude, OpenAI and Gemini. The system prompt and provider settings live here, in one place.

Speech work runs off the event loop so messages keep flowing. Audio is handled in memory or in a temp file deleted after the turn.

### Reply model

Settings in `.env`, applied on restart:

| Setting | Value |
|---|---|
| `LLM_PROVIDER` | `claude` (default), `openai` or `gemini` |
| `LLM_MODEL` | Model ID for that provider, default `claude-haiku-5-5` |
| `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY` | Only the chosen provider's key is needed |

- Each provider uses its official Python SDK. Their request details are checked against current documentation while planning.
- The same system prompt and plain-text history go to every provider, so switching needs no other change.
- Every provider reports one of: complete, cut off, refused or failed. Only a complete reply is added to history; cut off and refused are told to the user.
- Claude uses effort `low` *(my call)*. `claude-haiku-5-5` has no server-side refusal fallback.
- A missing key or unknown provider stops the backend at startup with a clear message *(my call)*.
- Use Gemini only on a paid key: free-tier content is used to improve Google's products.
- No automatic switching to another provider when one fails.

## Model comparison (checked 2026-12-25)

Monthly cost in dollars is the rupee figure divided by 92.87: about $0.60 for Haiku, so $5 of credit lasts about 8 months at this estimate. Assumes 50 questions a day, each about 2,000 input and 400 output tokens, at ₹92.87 to the dollar. These token counts are estimates. No caching discount; taxes and bank charges extra.

| Model | Input $/1M | Output $/1M | About ₹ a month | Note |
|---|---|---|---|---|
| Claude Haiku 5.5 | 0.1 | 0.5 | ₹56 | Chosen to start |
| Claude Sonnet 5.6 | 2 | 10 | ₹1,114 | Step up if answers are weak |
| Claude Opus 5.6 | 4 | 20 | ₹2,229 | Too costly for now |
| OpenAI gpt-6-luna | 0.1 | 0.5 | ₹56 | Supported by settings |
| OpenAI gpt-6.1-terra | 1 | 5 | ₹557 | Supported by settings |
| OpenAI gpt-6.2-sol | 2 | 10 | ₹1,114 | Supported by settings |
| Gemini 3.1 Flash-Lite | 0.25 | 1.5 | ₹153 | Shuts down 2027-05-07 |
| Gemini 3.5 Flash-Lite | 0.3 | 2.5 | ₹223 | Supported by settings |
| Gemini 3.8 Flash | 0.75 | 3.75 | ₹418 | Price doubles 2027-01-01 |
| Gemini 4 Carbon | 4 | 20 | ₹2,229 | Too costly for now |

| Local model on the laptop | none | none | ₹0 | Not installed or measured |

- Gemini has a free tier for its Flash models, but Google uses free-tier content to improve its products. Not suitable for personal conversations.
- A local model would share a 16 GB laptop with no dedicated GPU with Whisper and the emulator. Expect slow replies and weaker Hindi-English; neither is tested.
- Hindi-English quality has not been tested for any model here.
- A local model can be added later as another file behind the same interface.
- Supporting other providers changes what `PRD.md` and `ARCHITECTURE.md` say (the backend reasons with Claude). Update both during implementation.
- Sources: <https://platform.claude.com/docs/en/about-claude/pricing>, <https://developers.openai.com/api/docs/pricing>, <https://ai.google.dev/gemini-api/docs/pricing>, <https://ai.google.dev/gemini-api/docs/deprecations>.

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
| Model provider unreachable, rate limited or key rejected | `llm_failed` |
| Voice output fails (the reply text still arrives) | `tts_failed` |
| The reply hit the length limit | `reply_cut_off` |
| The model declined to answer | `reply_refused` |

## Mobile (built in the mobile project)

- Push-to-talk button, chat screen, sentence-by-sentence playback in order.
- Show "सुन रहा हूँ…", then the transcript, then the growing reply.
- Show an error if no message arrives for 60 seconds *(my call)*.
- Recording and playback libraries are chosen there.

## Testing

- pytest with fake speech and model services: message order, limits, each error, history, Origin check.
- Each provider file is tested against a faked SDK. A live call is tried only for providers that have a key.
- One real run on the laptop with a recorded clip, then on the emulator, with the time for each stage written down.

## Done when

A Hindi-English question asked on the emulator shows the transcript and reply and is spoken in the chosen male voice, and a follow-up question uses the earlier one.

## Open

- Nothing. Implementation sets `PIPER_VOICE_HI` and the default in `speak.py` to the chosen voice.
