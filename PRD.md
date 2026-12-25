# PRD — aura-backend

**Status:** Draft v0.1 · 2026-12-22
**Source:** condensed from this repo's `ARCHITECTURE.md`, `CLAUDE.md`, `SPRINT_STATUS.md` and the product requirements Ankit has stated. The full BRD (`aura_brd_development_plan.docx`) is the formal reference; where this file and the BRD differ, the BRD wins and this file should be corrected.

## 1. Purpose
AURA is a personal, voice-first AI assistant for one user (Ankit). `aura-backend` is the only component that reasons: it talks to the language model (Claude by default; OpenAI or Gemini by setting), third-party APIs and the database. The mobile app (React Native) and the web dashboard (Next.js) are thin clients that call this API.

## 2. Users and callers
- **Primary user:** Ankit (single-user system; no multi-tenant requirement).
- **Callers:** AURA mobile (Android) and `aura-web` over HTTP/REST. No other clients.

## 3. Goals
1. Turn a spoken or typed utterance into a structured action and run it, asking for confirmation first when the action is irreversible or costs money.
2. Keep the user's tasks, reminders, meetings (MoM), bills, accounts and people in one place, and answer questions about them.
3. Give honest assessments and push back instead of just agreeing.
4. Keep all secrets, reasoning and business logic server-side.

## 4. Non-goals
- No UI, no voice capture, no notification listening and no device control. Those belong to mobile.
- No storing of raw meeting audio; only the MoM summary is kept.
- No automatic recording or summarising triggered by tone. Raised-voice detection may only make AURA ask afterwards whether to save a summary.
- Not multi-user, not a public product.

## 5. Functional requirements
Each item is tagged with the release it belongs to in the sprint plan where known. "TBC" means confirm against the BRD before building.

| ID | Requirement | Release |
|---|---|---|
| B-1 | `GET /health` returns `{"status":"ok","service":"aura-backend"}`; runs on port 11023 in dev | R0 |
| B-2 | Liquibase-managed schema for users, tasks, task_history, reminders, mom_records, command_log, linked_accounts, bill_schedules, known_people, voice_profiles | R0 |
| B-3 | Central model client (`app/services/llm/`): Claude by default, OpenAI or Gemini by setting; model, system prompt and API key live in one place | R1 |
| B-4 | Speech loop support: STT → model → TTS orchestration (local Whisper / Piper, XTTS for voice cloning, cloud fallback only if chosen) | R0–R1 |
| B-5 | Command router: `POST /command` classifies an utterance against the action registry and dispatches by tier (native, deep link, MCP, accessibility/WebView, content generation) | R2 |
| B-6 | Action registry: versioned list of every action with name, description, parameters | R2 |
| B-7 | Confirmation gate: irreversible or cost-incurring actions are held until the user approves, then executed by a second call | R2 |
| B-8 | Command log: every command, classification and outcome recorded in `command_log` | R2 |
| B-9 | Tasks and reminders with ETA tracking and history; suggestions endpoint | R3 |
| B-10 | Smart date detection in spoken content, with a save prompt, then calendar automation via MCP | R3 |
| B-11 | Aggregated overview endpoint (counts of mail, messages, tasks, EMIs) for web and mobile home screens | R3 |
| B-12 | Email: Gmail/Outlook polling, skip promotional mail, produce speakable alerts | R4 |
| B-13 | Notification ingest: `POST /notifications/ingest` from the mobile listener; log, mute state and backlog processing | R4 |
| B-14 | Calendar MCP operations and a pending-confirmation queue | R3–R4 (TBC) |
| B-15 | MoM: generate minutes from a conversation transcript, store the summary in `mom_records` (inline or S3 pointer) | R5 |
| B-16 | Vision Q&A: accept a camera image and a question, answer via Claude | R5 |
| B-17 | Search endpoints | R5 (TBC) |
| B-18 | Accessibility/WebView automation actions returned to mobile for execution (EPFO, Swiggy status, etc.) | R6 |
| B-19 | Known people and voice profiles: tag people the user introduces ("my friend Avinash", "my wife Gunjan"); identify by relationship | R7 |
| B-20 | Identity verification inputs (voice, face) and personalization settings | R7 |
| B-21 | Financial: Account Aggregator integration (consent-based) for balances, transactions, EMI/mandate schedules across several banks; cross-account summary | R8 |
| B-22 | EPFO passbook read-after-login flow | R8 |
| B-23 | Bills and premiums (LIC, health, term, utilities): detect due dates from email/SMS or manual entry; background due-date scan | R8 (TBC) |
| B-24 | Document vault: DigiLocker retrieval; Aadhaar/PAN and other sensitive documents only via the hardened S3 bucket path | R8 |
| B-25 | Content generation (Veo, OpenAI image, Gamma, Shotstack, Framer, etc.) with cost disclosure before each metered call | later (TBC) |
| B-26 | Multi-language: explain content in a requested language | R1+ (TBC) |
| B-27 | Background workers (Redis queue): email polling, AA sync, backlog notifications, bill-due scan | with the feature each serves |

## 6. Non-functional requirements
- **Security:** never capture, store or transmit an OTP or payment PIN. Payment-confirmation and credential-entry handlers are blocked in code, not just by convention. Social integrations use read-only OAuth scopes only. Passwords are never typed by the app; WebView passwords use OS autofill.
- **Secrets:** `ANTHROPIC_API_KEY`, AWS keys and DB password live only in `.env`, which is gitignored. Nothing secret reaches web or mobile clients.
- **Cost:** tell the user the cost before any metered action runs.
- **Data:** Liquibase owns schema changes (new `vN-*.sql` file; never edit an applied changeset, never Alembic). SQLAlchemy only reads and writes rows.
- **Storage:** bulk and sensitive data in S3 (`aura-sensitive-docs`, `aura-documents`, `aura-mom-records`, `aura-media`, `aura-backups`); local disk only for short-lived temp files.
- **Reliability:** long-running work goes to background workers, not inline requests.
- **Local-first voice:** default TTS is local, male, friendly; voice cloning from a supplied sample, falling back to the default preset.

## 7. Release scope for this repo
Backend is active in every release (R0–R9). Order and sequencing are in `SPRINT_STATUS.md`; do only the current sprint.

## 8. Acceptance — Sprint 1 (R0 Foundation)
- [x] `GET /health` reachable from the browser and from `aura-web` (CORS allows `localhost:3000`).
- [x] Liquibase update applies and all 10 tables plus the two Liquibase tables exist in the `aura` database.
- [x] `test_claude.py` returns a greeting from Claude (API key and connection work).
- [x] Whisper STT works standalone.
- [x] Piper TTS works standalone.

## 9. Open questions
1. **Where Aadhaar/PAN live.** Earlier discussion favoured keeping them on the device only; the architecture and CLAUDE.md rule say the hardened S3 bucket, never local disk. Decide which, then make both docs agree.
2. ~~**STT/TTS location**~~ Decided 2026-12-25: on the backend (Whisper/Piper). See `docs/superpowers/specs/2026-12-25-core-voice-loop-design.md`.
3. **Account Aggregator:** access needs a licensed AA/FIU partner; which provider, and is a sandbox enough for early sprints?
4. **Email providers:** Gmail only first, or Outlook in the same release?
5. **Content-generation vendors:** which ones are in scope for v1, given they cost money per call?
