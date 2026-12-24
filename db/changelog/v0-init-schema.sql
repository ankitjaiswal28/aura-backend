--liquibase formatted sql

--changeset ankit:1
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(120) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
--rollback DROP TABLE users;

--changeset ankit:2
CREATE TABLE tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    title VARCHAR(255) NOT NULL,
    eta DATE,
    status VARCHAR(20) NOT NULL DEFAULT 'open',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ
);
--rollback DROP TABLE tasks;

--changeset ankit:3
-- Logs every task ever created/completed — used for the proactive-suggestion
-- pattern-detection feature (Phase 3).
CREATE TABLE task_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    title VARCHAR(255) NOT NULL,
    day_of_week SMALLINT, -- 0=Sunday .. 6=Saturday, used for recurring-pattern detection
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
--rollback DROP TABLE task_history;

--changeset ankit:4
-- Dates/deadlines confirmed by the user via the smart date-intelligence
-- flow (Phase 3), including bill/premium due dates.
CREATE TABLE reminders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    title VARCHAR(255) NOT NULL,
    remind_at TIMESTAMPTZ NOT NULL,
    source VARCHAR(50), -- email, whatsapp, manual, bill
    source_ref TEXT,     -- original message/snippet the date was detected from
    confirmed BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
--rollback DROP TABLE reminders;

--changeset ankit:5
-- Minutes-of-meeting summaries only. Raw audio is never stored per the
-- BRD's privacy requirements.
CREATE TABLE mom_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    title VARCHAR(255),
    transcript TEXT,
    summary TEXT NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL,
    s3_key TEXT -- pointer into the aura-mom-records S3 bucket, if stored there instead of inline
);
--rollback DROP TABLE mom_records;

--changeset ankit:6
-- Every voice utterance heard, its classified action, and its execution
-- status — powers the Command Log screen (Phase 2).
CREATE TABLE command_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    heard_text TEXT NOT NULL,
    classified_action VARCHAR(100),
    action_params JSONB,
    status VARCHAR(20) NOT NULL, -- executed, awaiting_confirmation, clarifying, failed
    result_text TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
--rollback DROP TABLE command_log;

--changeset ankit:7
-- Bank accounts linked via Account Aggregator, and EPFO account references
-- (Phase 8). Each independently revocable per the BRD.
CREATE TABLE linked_accounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    account_type VARCHAR(30) NOT NULL, -- bank, epfo
    provider VARCHAR(100),             -- e.g. HDFC, SBI, EPFO
    masked_number VARCHAR(30),
    consent_handle TEXT,               -- Account Aggregator consent handle, never the raw credential
    last_synced_balance NUMERIC(14,2),
    last_synced_at TIMESTAMPTZ,
    revoked BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
--rollback DROP TABLE linked_accounts;

--changeset ankit:8
-- LIC/insurance premiums, electricity bills — auto-detected or manually
-- entered (Phase 3/8).
CREATE TABLE bill_schedules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    label VARCHAR(150) NOT NULL,
    amount NUMERIC(12,2),
    due_day_of_month SMALLINT,
    recurring BOOLEAN NOT NULL DEFAULT true,
    source VARCHAR(30), -- email, sms, manual
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
--rollback DROP TABLE bill_schedules;

--changeset ankit:9
-- Voice/face-tagged relationships (Phase 7) — identification only, never
-- tied to any automatic recording behavior.
CREATE TABLE known_people (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    name VARCHAR(120) NOT NULL,
    relationship VARCHAR(60), -- e.g. friend, wife, colleague
    voiceprint_s3_key TEXT,
    face_ref_s3_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
--rollback DROP TABLE known_people;

--changeset ankit:10
-- The primary user's own voiceprint and optional cloned-voice sample
-- reference (Phase 7).
CREATE TABLE voice_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id),
    voiceprint_s3_key TEXT,
    cloned_voice_sample_s3_key TEXT,
    use_cloned_voice BOOLEAN NOT NULL DEFAULT false,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
--rollback DROP TABLE voice_profiles;
