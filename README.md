# AURA backend

The server behind AURA, a personal voice assistant. It turns speech into text
(Whisper), asks a model for the reply (Claude by default) and speaks it (Piper).
FastAPI, Python, port **11023**.

| Part | Repository |
|---|---|
| Backend (this one) | [aura-backend](https://github.com/ankitjaiswal28/aura-backend) |
| Android app | [aura](https://github.com/ankitjaiswal28/aura) |
| Web dashboard | [aura-web](https://github.com/ankitjaiswal28/aura-web) |

## Install on a new Windows machine

Needed to run the voice assistant:

| Software | Version used here | Link |
|---|---|---|
| Git | 2.49 | <https://git-scm.com/downloads> |
| Python (tick "Add to PATH") | 3.13 (3.12 also works) | <https://www.python.org/downloads/> |

Needed only for the database, which no feature uses yet:

| Software | Version used here | Link |
|---|---|---|
| PostgreSQL | 13 | <https://www.postgresql.org/download/windows/> |
| Java (JDK) | 17 | <https://adoptium.net/temurin/releases/?version=17> |
| Liquibase CLI | 5.0.2 | <https://www.liquibase.com/download> |
| PostgreSQL JDBC driver | current | <https://jdbc.postgresql.org/download/> |

Python packages come from `requirements.txt`. The setup script also downloads
the Whisper model (about 1.6 GB, needs about 4 GB of memory) and the Piper
voices.

## Keys and accounts

| Key | Needed? | Where to get it |
|---|---|---|
| `ANTHROPIC_API_KEY` | Yes (default model) | <https://console.anthropic.com/> |
| `OPENAI_API_KEY` | Only with `LLM_PROVIDER=openai` | <https://platform.openai.com/api-keys> |
| `GEMINI_API_KEY` | Only with `LLM_PROVIDER=gemini` | <https://aistudio.google.com/apikey> |
| `DATABASE_URL` | Only for the database | your PostgreSQL login |

Put them in `.env`, which is never committed. Replies from Claude, OpenAI or
Gemini are **paid per use**. Whisper and Piper run on your machine and need no
key.

## First-time setup

```powershell
git clone https://github.com/ankitjaiswal28/aura-backend.git
```

```powershell
cd aura-backend
```

```powershell
scripts\setup.bat
```

This creates the virtual environment, installs packages, creates `.env` and
downloads the models. Then open `.env` and set `ANTHROPIC_API_KEY`.

Check the key (one small paid call):

```powershell
venv\Scripts\python test_claude.py
```

### Database (optional for now)

Set `DATABASE_URL` in `.env`, then:

```powershell
scripts\setup-db.bat
```

Copy `db\liquibase.properties.example` to `db\liquibase.properties`, fill it in,
and from the `db` folder run:

```powershell
liquibase update
```

Details: [db/README.md](db/README.md).

## Run

```powershell
scripts\run.bat
```

- <http://localhost:11023/health> should return `{"status": "ok", ...}`
- <http://localhost:11023/docs> is the interactive API page

Startup takes a while because Whisper loads first.

## API

| Endpoint | Purpose |
|---|---|
| `GET /health` | Is the server up |
| `GET /` | Welcome message |
| `WS /voice` | One conversation: send a recording, receive the reply |

`/voice`: send a recording (m4a or wav, up to 60 s or 5 MB) as one binary
message. The server sends `status`, `transcript`, `reply_delta` and `audio`
messages (each `audio` is followed by the WAV bytes of one sentence), then
`done`, or `error` with a code. History lasts as long as the connection.

## Settings (`.env`)

| Setting | Default | Meaning |
|---|---|---|
| `LLM_PROVIDER` | `claude` | `claude`, `openai` or `gemini` |
| `LLM_MODEL` | `claude-haiku-5-5` | Required for `openai` and `gemini` |
| `WHISPER_MODEL` | `large-v3-turbo` | Smaller is faster and less accurate |
| `WHISPER_LANGUAGE` | `hi` | `hi` for Hindi mixed with English, or `auto` |
| `PIPER_VOICE`, `PIPER_VOICE_HI` | see `.env.example` | Voices; CC BY-NC-SA 4.0 (non-commercial) |
| `CORS_ORIGINS` | local web app | Browsers allowed to call the API |
| `VOICE_ORIGINS` | emulator and local | Who may open `/voice` |

Restart the server after changing them. Transcription takes roughly 10-30 s per
recording on a laptop CPU.

## Try it without the app

```powershell
venv\Scripts\python scripts\transcribe.py <audio file>
```

```powershell
venv\Scripts\python scripts\speak.py "Hello"
```

`scripts\voice_client.py` talks to a running server.

## Tests

```powershell
venv\Scripts\python -m pip install -r requirements-dev.txt
```

```powershell
venv\Scripts\python -m pytest
```

## Possible later

Not built: saved conversation history, typed questions, live speech-to-text
while speaking (for example Sarvam AI, a paid API), Marathi and Sindhi,
reminders, integrations and web search.

## Sprint status

Sprint 1 (foundation) and Sprint 2 (core voice loop) are complete. Next is
Sprint 3-4: continuous listening and command routing. See
[SPRINT_STATUS.md](SPRINT_STATUS.md), [ARCHITECTURE.md](ARCHITECTURE.md) and
[PRD.md](PRD.md).
