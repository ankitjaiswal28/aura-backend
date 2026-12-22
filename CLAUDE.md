# CLAUDE.md — aura-backend (AURA backend)

## What this repo is
The central FastAPI backend for AURA, a personal AI assistant. Full
architecture is documented in `ARCHITECTURE.md` in this same folder — read
it before making structural changes.

## Before doing anything else
1. Read `ARCHITECTURE.md` in this repo.
2. Read `SPRINT_STATUS.md` (same folder) to see the current sprint and
   which checklist items are still open for this repo specifically.
3. Only work on tasks listed under the **current sprint** for **this repo**.
   Do not start work belonging to a later sprint even if it seems related —
   the sprint plan sequences things deliberately (see the "Notes on
   Sequencing" section of the sprint plan for why).

## Database migrations — Liquibase, not Alembic
Schema changes go through **Liquibase**: an XML master changelog
(`db/changelog/db.changelog-master.xml`) including versioned, formatted-SQL
changeset files (`v0-init-schema.sql`, `v1-...sql`, ...), matching the same
convention used in ecm-backend. See `db/README.md`. Never introduce Alembic
or another migration tool. When a new table or column is needed, add a new
`vN-<description>.sql` file and include it in the master changelog — never
edit an already-applied changeset.

## Non-negotiable rules (apply regardless of sprint)
- Never write code that captures, stores, or transmits an OTP or payment PIN.
- Any endpoint touching payment confirmation or credential entry must
  require explicit user confirmation — no auto-execution.
- All social-platform integrations use read-only OAuth scopes only.
- Sensitive documents (Aadhaar, PAN) go through the hardened S3 bucket
  path (`aura-sensitive-docs`), never local disk, never a general bucket.

## After finishing a task
Update the checkbox for it in `SPRINT_STATUS.md` before ending the session,
so the next session (or the next repo's session) has an accurate picture.

## Companion repos
This backend is called by two sibling repos, not included here:
`aura-web` (Next.js) and the mobile app (React Native). Neither should
ever contain business logic that belongs here — they call this backend's
API, they don't duplicate its reasoning.

## Docs map
| File | Purpose |
|---|---|
| `PRD.md` | What this repo must do, scope, non-goals, acceptance criteria and open questions (read before starting a feature) |
| `ARCHITECTURE.md` | How the backend is structured (read before structural changes) |
| `SPRINT_STATUS.md` | Current sprint + open checklist items (source of truth) |
| `db/README.md` | Liquibase usage and migration convention |
| `scripts/setup.bat`, `scripts/run.bat` | One-time Windows setup (venv, deps, .env) and dev server on port 11023 |
| `scripts/setup-db.bat` | Checks Postgres login (from `.env` DATABASE_URL) and creates the `aura` database if missing |

## Workflow & skills (superpowers)
This repo has no UI, so no design skills apply here. Use the superpowers
process skills, in this order:
1. `superpowers:brainstorming` — before any new feature or behaviour change
   (skip for trivial one-line fixes).
2. `superpowers:writing-plans` — turn the agreed design into a plan; keep
   specs/plans under `docs/superpowers/` and commit them.
3. `superpowers:test-driven-development` — for routers, services, the
   command router / confirmation gate. Tests with pytest.
4. `superpowers:systematic-debugging` — for any bug, before proposing a fix.
5. `superpowers:verification-before-completion` — run the command (e.g.
   `curl localhost:11023/health`, pytest, Liquibase `status`) and show the
   output **before** ticking a box in `SPRINT_STATUS.md`.
6. `superpowers:requesting-code-review` — at the end of each sprint, before
   tagging a release.

One task per session. Use plan mode (Shift+Tab) for anything touching more
than one file. Explain the approach before editing.
