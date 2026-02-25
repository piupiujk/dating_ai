-- Migration: 001_initial_schema
-- Creates all tables for DatingCoachBot per PRD §7.1–7.4

-- ─────────────────────────────────────────────────────────────────────────────
-- ENUM types
-- ─────────────────────────────────────────────────────────────────────────────

CREATE TYPE goal_enum AS ENUM (
    'серьёзные_отношения',
    'встречи',
    'общение',
    'не_знаю'
);

CREATE TYPE gender_enum AS ENUM (
    'мужчина',
    'женщина',
    'другое'
);

CREATE TYPE seeking_enum AS ENUM (
    'мужчину',
    'женщину',
    'не_важно'
);

CREATE TYPE platform_enum AS ENUM (
    'twinby',
    'leonardo',
    'both'
);

CREATE TYPE communication_style_enum AS ENUM (
    'серьёзный',
    'игривый',
    'романтичный',
    'смешанный'
);

CREATE TYPE message_role_enum AS ENUM (
    'user',
    'match'
);

-- ─────────────────────────────────────────────────────────────────────────────
-- 7.1 Table: users
-- ─────────────────────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS users (
    id                  BIGINT PRIMARY KEY,              -- Telegram user ID
    username            VARCHAR(255),                    -- Telegram username (nullable)
    goal                goal_enum,
    gender              gender_enum,
    seeking             seeking_enum,
    age                 INTEGER,
    platform            platform_enum,
    communication_style communication_style_enum,
    interests           TEXT,
    is_premium          BOOLEAN NOT NULL DEFAULT FALSE,
    premium_until       TIMESTAMPTZ,
    free_profile_scans  INTEGER NOT NULL DEFAULT 3,
    free_chat_helps     INTEGER NOT NULL DEFAULT 5,
    onboarding_completed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Auto-update updated_at on row change
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ─────────────────────────────────────────────────────────────────────────────
-- 7.2 Table: contacts
-- ─────────────────────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS contacts (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name          VARCHAR(255) NOT NULL,
    platform      platform_enum,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_activity TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ─────────────────────────────────────────────────────────────────────────────
-- 7.3 Table: messages
-- ─────────────────────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS messages (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    contact_id UUID NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
    user_id    BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role       message_role_enum NOT NULL,
    content    TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ─────────────────────────────────────────────────────────────────────────────
-- 7.4 Table: payments
-- ─────────────────────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS payments (
    id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id              BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    telegram_payment_id  VARCHAR(255) NOT NULL,
    stars_amount         INTEGER NOT NULL,
    subscription_months  INTEGER NOT NULL,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ─────────────────────────────────────────────────────────────────────────────
-- Row Level Security (enabled; dev-stage policies allow service role full access)
-- ─────────────────────────────────────────────────────────────────────────────

ALTER TABLE users    ENABLE ROW LEVEL SECURITY;
ALTER TABLE contacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE payments ENABLE ROW LEVEL SECURITY;
