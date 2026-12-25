# AURA — Sprint Status (single source of truth)

> Update this file's checkboxes and "Current Sprint" line after every coding
> session, in every repo. Claude Code reads this at the start of a session
> via CLAUDE.md, so this file is how it knows what's already built and what
> to do next — no need to re-explain verbally each time.

## Current Sprint
**Sprint 3–4 — R2: Continuous Listening + Routing** (Backend, Mobile)

No web work in Sprint 3–4. The next web sprint is 5–6.

## Where things live
- Backend (`aura-backend`): `D:\Personal\My Projects\Python\3.13.18\aura-backend`
- Web (`aura-web`): `D:\Personal\My Projects\Next Js\aura-web`
- Mobile (AURA): docs in `D:\Personal\My Projects\Mobile App`, app in its `AURA\` subfolder

## Repo ↔ Sprint Map
Not every sprint touches every repo. Check which repos are "active" for the
current sprint before starting work in any one of them.

| Sprint | Release | Backend | Web | Mobile |
|---|---|---|---|---|
| 1 | R0 Foundation | ✅ active | ✅ active | ✅ active |
| 2 | R1 Core Voice Loop | ✅ active | — | ✅ active |
| 3–4 | R2 Continuous Listening + Routing | ✅ active | — | ✅ active |
| 5–6 | R3 Personal Data Layer | ✅ active | ✅ active | ✅ active |
| 7–8 | R4 Communications | ✅ active | ✅ active | ✅ active |
| 9–10 | R5 Recording, Vision, Search | ✅ active | ✅ active | ✅ active |
| 11–12 | R6 Device & App Control | ✅ active | — | ✅ active |
| 13 | R7 Identity & Personalization | ✅ active | — | ✅ active |
| 14–16 | R8 Sensitive Integrations | ✅ active | ✅ active | ✅ active |
| 17 | R9 Polish & Parity | ✅ active | ✅ active | ✅ active |

If a repo shows "—" for the current sprint, there is nothing to build there
right now — don't start unrelated work in it just because a session is open.

## Sprint 1 Checklist (done 2026-12-24)

**Backend**
- [x] FastAPI scaffold + /health endpoint
- [x] requirements.txt, .env.example
- [x] Database schema — Liquibase (XML master changelog + versioned formatted-SQL changesets, matching ecm-backend's convention) for users, tasks, task_history, reminders, mom_records, command_log, linked_accounts, bill_schedules, known_people, voice_profiles (verified: applies and rolls back cleanly against Postgres 16)
- [x] Local STT (Whisper) working standalone (`scripts/transcribe.py`, faster-whisper `small` on CPU; Hindi/English mix accuracy is weak — revisit before Sprint 2)
- [x] Local TTS (Piper) working standalone (`scripts/speak.py`, voice `en_US-ryan-medium`; reads Hindi badly)

**Web**
- [x] Next.js shell created (JavaScript)
- [x] Backend health-check wired on homepage

**Mobile**
- [x] React Native overlay files created (App.js, HomeScreen.js, api.js) — from the old `jarvis-mobile` folder
- [x] Real RN project generated: `AURA` (React Native 0.89.0, package `com.aura`) at `D:\Personal\My Projects\Mobile App\AURA`
- [x] Convert generated TypeScript files to JavaScript (project rule: JS, no TS)
- [x] Overlay applied, confirmed running on the emulator (Pixel 8, API 36), backend health check passes

## Sprint 3–4 Checklist (current)
**Sprint 3–4 — R2: Continuous Listening + Routing**. Backend + Mobile only.

- [ ] Type a question as well as speaking it: text box in the app, text input on the backend (added 2026-12-25)
- [ ] Continuous call mode, hands-free like a voice call: mic stays on, detects when you start and stop speaking, you can interrupt the reply, keeps working in the background through a foreground service with a notification (added 2026-12-25)
- [ ] Command routing for spoken and typed requests: the backend decides whether it is a question or a command (`POST /command`), the phone runs native and deep-link actions, and actions that need approval ask for confirmation first (PRD M-4; added 2026-12-25)

## Sprint 2 Checklist (done 2026-12-25)
**Sprint 2 — R1: Core Voice Loop**. Backend + Mobile only.

**Decided (2026-12-25)** — design: `aura-backend/docs/superpowers/specs/2026-12-25-core-voice-loop-design.md`
- STT and TTS run on the backend (laptop), with local Whisper and Piper.
- Replies stream over a WebSocket; AURA answers in the user's language, in a male voice (Hindi: `hi_IN-pratham-medium`).
- Reply model: start with `claude-haiku-5-5`; switchable to OpenAI or Gemini by settings.
- AURA remembers the current conversation only; it is not saved to the database. Saved history moves to Sprint 5–6.

**Backend**
- [x] STT→Claude→TTS loop
- [x] System prompt

**Mobile**
- [x] Push-to-talk mic input
- [x] Basic chat screen
- [x] Spoken answer played back
- [x] Opening animation, animated splash, launcher icon and AURA home screen (added 2026-12-25)

## Deferred to a later sprint (do not start early)
**Sprint 5–6 — R3: Personal Data Layer**
- [ ] Save conversation history in the database (deferred from Sprint 2)

## Parked ideas (asked 2026-12-25, sprint not decided)
- [ ] Live voice-to-text while speaking (suggested: Sarvam AI streaming; needs its API key, has a per-use cost, audio leaves the laptop)
- [ ] Marathi and Sindhi support, speech in and spoken reply (backend now forces Hindi; no confirmed local voice for either)
- [ ] Keep recorded audio and search it later (builds on the Sprint 9–10 recording feature): overlapping audio chunks in file storage (disk or MinIO), a vector database holding each chunk's transcript embedding, file path and start/end time, so AURA can answer questions from recordings (RAG) and join the matching chunks into a clip with ffmpeg; needs consent before recording other people (added 2026-12-25)
- Weather and other live information: already planned as live web search, Sprints 9–10

---
Full detail (formal requirements, cost estimates, complete 17-sprint plan)
lives in `C:\Users\ankit.jaiswal\OneDrive - Hridayam Soft Solutions Pvt. Ltd\Personal\Documentation\JARVIS\`
— for human reference, not required reading for a coding session:
`jarvis_brd_development_plan.docx`, `jarvis_sprint_release_plan.docx`,
`jarvis_build_checklist.docx`. This file (SPRINT_STATUS.md) is the
condensed version Claude Code actually needs.

## Keeping this file in sync
The same file exists in `aura-backend`, `aura-web` and the mobile project (`AURA`, in both `Mobile App` and `Mobile App\AURA`).
When you tick a box in one repo, copy the updated file over the other two
(or tell the user to) so every Claude Code session sees the same state.
Last synced: 2026-12-25 (Sprint 2 done; Sprint 3-4 is current, with no web work).
