# AURA Backend — Sprint 1 (R0: Foundation)

## Setup

Needs Python 3.13 (or 3.12), PostgreSQL, Java 11+ and the Liquibase CLI.

1. Install everything (venv, dependencies, `.env`, Whisper and Piper models):
   ```
   scripts\setup.bat
   ```

2. Edit `.env`: set `ANTHROPIC_API_KEY` and `DATABASE_URL`.

3. Create the `aura` database (needs `psql` on your PATH):
   ```
   scripts\setup-db.bat
   ```

4. Create the tables. Copy `db\liquibase.properties.example` to
   `db\liquibase.properties`, fill it in, then from `db\`:
   ```
   liquibase update
   ```
   More detail is in [db/README.md](db/README.md).

## Run the backend

```
scripts\run.bat
```

Then open in a browser:
- http://localhost:11023/health  → should return `{"status": "ok", ...}`
- http://localhost:11023/docs    → interactive API docs (FastAPI gives you this for free)

## Test your Claude API key

```
venv\Scripts\python test_claude.py
```

This makes one small paid API call.

If it prints a short AURA-style greeting from Claude, your key and connection are working end to end.

## Tests

```
venv\Scripts\python -m pip install -r requirements-dev.txt
```
```
venv\Scripts\python -m pytest
```

## Speech scripts

```
venv\Scripts\python scripts\transcribe.py <audio file>
```
```
venv\Scripts\python scripts\speak.py "Hello"
```

Listening uses Whisper `large-v3-turbo`, set for Hindi mixed with English (about
4 GB of memory, and 10-14 s per recording on a laptop CPU). Speaking picks the
Hindi voice when the text is in Hindi script and the English voice otherwise,
so write Hindi as नमस्ते, not "namaste". Both voices are CC BY-NC-SA 4.0
(non-commercial). Settings are in `.env.example`.

## Voice endpoint

`ws://localhost:11023/voice` — one connection is one conversation. Send a
recording (m4a or wav, up to 60 s or 5 MB) as one binary message. The server
sends back `status`, `transcript`, `reply_delta` and `audio` messages (each
`audio` is followed by the WAV bytes of one sentence), then `done`, or an
`error` with a code. History lasts as long as the connection.

The server loads Whisper when it starts, so startup takes a while and fails if
the model settings below are wrong.

## Which model writes the replies

Set in `.env`, then restart the backend:

| `LLM_PROVIDER` | Key needed | `LLM_MODEL` |
|---|---|---|
| `claude` (default) | `ANTHROPIC_API_KEY` | default `claude-haiku-5-5` |
| `openai` | `OPENAI_API_KEY` | required |
| `gemini` | `GEMINI_API_KEY` (use a paid key) | required |

Every reply is a paid API call. There is no automatic switch between providers.

## Folder structure

```
aura-backend/
├── main.py               # FastAPI entrypoint (/health lives here)
├── requirements.txt
├── .env.example
├── test_claude.py        # manual Claude API key check
├── scripts/              # setup, run, transcribe.py, speak.py
├── tests/
├── db/
│   ├── README.md                     # Liquibase setup and usage instructions
│   ├── liquibase.properties.example  # connection config template
│   └── changelog/
│       ├── db.changelog-master.xml   # master changelog (includes each versioned file)
│       └── v0-init-schema.sql        # initial schema, all 10 core tables
└── app/
    ├── routes/           # API route handlers go here
    ├── models/           # SQLAlchemy ORM models
    └── services/         # claude_client.py, stt.py, tts.py, command_router.py go here later
```

Sprint progress is tracked in [SPRINT_STATUS.md](SPRINT_STATUS.md).
