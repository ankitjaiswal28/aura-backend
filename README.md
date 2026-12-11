# Jarvis Backend — Sprint 1 (R0: Foundation)

## Setup

1. Place this folder at your backend path:
   `D:\Personal\My Projects\Python\3.13.18\aura-backend`

2. Create a virtual environment and install dependencies:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and paste in your real Anthropic API key:
   ```
   copy .env.example .env
   ```
   Then edit `.env` and set `ANTHROPIC_API_KEY=sk-ant-...` (your real key).

## Run the backend

```
uvicorn main:app --reload --port 11023
```

Then open in a browser:
- http://localhost:11023/health  → should return `{"status": "ok", ...}`
- http://localhost:11023/docs    → interactive API docs (FastAPI gives you this for free)

## Test your Claude API key

```
python test_claude.py
```

If it prints a short Jarvis-style greeting from Claude, your key and connection are working end to end.

## Folder structure

```
aura-backend/
├── main.py              # FastAPI entrypoint (/health lives here)
├── requirements.txt
├── .env.example
├── test_claude.py        # standalone Claude API key test
├── db/
│   ├── README.md              # Liquibase setup and usage instructions
│   ├── liquibase.properties    # Liquibase connection config
│   └── changelog/
│       ├── db.changelog-master.xml  # master changelog (XML, includes each versioned file)
│       └── v0-init-schema.sql        # initial schema — all 10 core tables (formatted SQL changesets)
└── app/
    ├── routes/            # API route handlers go here (add as you build features)
    ├── models/            # SQLAlchemy ORM models (runtime queries against the Liquibase-managed schema)
    └── services/          # claude_client.py, stt.py, tts.py, command_router.py go here later
```

## Sprint 1 checklist progress
- [x] FastAPI backend scaffold created
- [x] Basic /health endpoint
- [x] Database schema — Liquibase changelogs created and verified (see db/README.md)
- [ ] Local STT (Whisper) working standalone
- [ ] Local TTS (Piper) working standalone
- [ ] Android app shell created
- [ ] Next.js web app shell created
