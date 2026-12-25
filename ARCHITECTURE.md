# AURA Backend — Architecture

## Overview
The backend is the central nervous system of AURA. It is the only component that talks to Claude, third-party APIs, and the database — both the mobile app and the web app are thin clients that call this backend over HTTP and render what it returns.

```
┌─────────────┐      ┌─────────────┐
│  Mobile App  │      │   Web App    │
│ (React Native)      │  (Next.js)   │
└──────┬───────┘      └──────┬───────┘
       │        HTTP/REST     │
       └───────────┬──────────┘
                    ▼
          ┌───────────────────┐
          │   AURA Backend   │
          │     (FastAPI)      │
          └─────────┬──────────┘
                     │
   ┌─────────────────┼──────────────────┐
   ▼                 ▼                  ▼
Claude API      PostgreSQL         Third-party APIs
(reasoning,     (users, tasks,     (Gmail, Calendar,
 vision, MoM)    reminders, MoM,    Account Aggregator,
                 command_log)       DigiLocker, Gamma,
                                    Veo, OpenAI, Framer…)
```

## What exists today (end of Sprint 2)

| Part | Files |
|---|---|
| `GET /`, `GET /health`, CORS | `main.py` |
| `WS /voice`: one connection is one conversation | `app/routes/voice.py` |
| A turn: speech to text, model reply, sentence-by-sentence speech | `app/services/voice_turn.py` |
| Local Whisper and Piper | `app/services/stt_service.py`, `tts_service.py` |
| Claude (default), OpenAI, Gemini | `app/services/llm/` |
| Initial database schema, not used by any code yet | `db/changelog/` |

**Everything else below is the plan**, not built: the command router, action
registry, integrations, ORM models, S3 and background workers.

`/voice` details:

- Only listed origins may open it (`VOICE_ORIGINS`); it has no login, and the
  server listens on this PC only by default.
- A recording is m4a or wav, up to 5 MB and 60 s; decoding stops past 60 s.
- One transcription runs at a time, also after a client disconnects.
- At most 2 recordings wait on a connection; more closes it.
- Audio is handled in memory and never written to disk. History (20 turns) lives
  only as long as the connection. Only text goes to the model provider.

## Core Components

### 1. API Layer (`app/routes/`)
Standard REST endpoints the mobile and web apps call directly — e.g. tasks, calendar, inbox, financial overview, settings. Each route is a thin controller that delegates to a service.

### 2. Command Router (`app/services/command_router.py`)
The heart of the voice-driven experience. Receives a transcribed utterance, sends it to Claude for intent classification against the **action registry**, and dispatches the result to the correct handler:

| Tier | Handler | Examples |
|---|---|---|
| Native | Returned to mobile app to execute locally | Calls, SMS, alarms, flashlight, TV cast |
| Deep link | Returned to mobile app with a constructed URI | WhatsApp chat open, GPay pre-fill |
| MCP | Backend calls an MCP server directly | Gmail send, Calendar event creation, Framer update |
| Accessibility/WebView automation | Returned to mobile app to execute via native module | EPFO portal, Swishy, Swiggy status |
| Content generation | Backend calls the relevant third-party API | Veo (video), OpenAI (image), Gamma (PPT) |

Any action flagged as irreversible or cost-incurring is held in a **confirmation-gate** state until the user approves it.

### 3. Action Registry (`app/services/action_registry.py`)
A structured, versioned list of every action AURA can take, described the same way Claude tool-use definitions are — name, description, parameters. This is what Claude reasons against when classifying intent, and what the command router uses to know how to dispatch each action.

### 4. Model Providers (`app/services/llm/`)
One interface for the language model, with one file each for Claude (default), OpenAI and Gemini, picked by `LLM_PROVIDER` / `LLM_MODEL`. Model, system prompt and API key handling live here only. Spoken conversation uses it today (`app/services/voice_turn.py`, `WS /voice`); intent classification, vision, MoM and summaries are later sprints.

### 5. Integration Services (`app/services/`)
One module per external integration, each isolated so a change to one provider doesn't ripple elsewhere:
- `email_service.py` — Gmail/Outlook polling, promo filtering
- `notification_service.py` — ingests events forwarded from the mobile app's notification listener
- `calendar_service.py` — MCP-based calendar operations
- `financial_service.py` — Account Aggregator integration
- `epfo_service.py` — EPFO passbook read-after-login flow
- `digilocker_service.py` — government document retrieval
- `content_gen_service.py` — Veo, OpenAI, Gamma, Shotstack, Framer, Meta Model API, YouMind
- `tts_service.py` / `stt_service.py` — voice processing orchestration (local Whisper/Piper/XTTS, or cloud fallback)

### 6. Database Layer (`db/changelog/` + `app/models/`)
Schema is managed via **Liquibase** — an XML master changelog (`db/changelog/db.changelog-master.xml`) including versioned, formatted-SQL changeset files (`v0-init-schema.sql`, `v1-...sql`, etc.), matching the same convention used in other Hridayam Soft projects (e.g. ecm-backend). See `db/README.md`. `app/models/` holds the SQLAlchemy ORM models used at runtime to query the schema Liquibase creates; the two are kept in sync manually (Liquibase owns schema changes, SQLAlchemy only reads/writes rows). Core tables: `users`, `tasks`, `task_history`, `reminders`, `mom_records`, `command_log`, `linked_accounts`, `bill_schedules`, `known_people`, `voice_profiles`.

### 7. Storage
Sensitive and bulk data lives in S3, not on the backend's local disk (see the BRD's S3 Storage Architecture): `aura-sensitive-docs`, `aura-documents`, `aura-mom-records`, `aura-media`, `aura-backups`. Today nothing is stored: audio stays in memory.

### 8. Background Workers
Scheduled/queued jobs (Redis-backed) for anything that can't happen inline with a request: email polling, Account Aggregator sync, backlog-notification processing, bill-due-date scanning.

## Request Flow

**Today (spoken conversation):** the app sends a recording on `WS /voice`; the
server streams back `status`, `transcript`, `reply_delta`, `audio` (followed by
WAV bytes), then `done` or `error`.

**Planned (voice commands):**
1. The transcribed or typed text goes to the command router
2. Command router sends it to Claude with the action registry as context
3. Claude returns a structured action (e.g., `{"action": "add_task", "title": "...", "eta": "Friday"}`)
4. If irreversible/cost-incurring → response includes a confirmation prompt; mobile app shows it, user confirms, a second call executes it
5. Otherwise → backend executes directly (e.g., inserts the task), logs it to `command_log`, returns a spoken-ready response string
6. The backend speaks the result with Piper and the app plays it

## Security Boundaries (non-negotiable, enforced at this layer)
- No endpoint ever accepts or stores an OTP or payment PIN.
- Any handler touching payment confirmation or credential entry is hard-blocked at the code level, not just by convention.
- All social integrations use read-only OAuth scopes only.
- Sensitive document endpoints require the hardened S3 bucket path, never local disk or a general-purpose bucket.

## Tech Stack
FastAPI · PostgreSQL · Liquibase (schema migrations) · Redis · SQLAlchemy (ORM, runtime queries only) · Anthropic, OpenAI and Google GenAI SDKs · AWS S3 · Uvicorn
