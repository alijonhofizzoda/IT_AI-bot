-- Separate tables for the Cloudflare Telegram pilot. No PostgreSQL export.
CREATE TABLE IF NOT EXISTS tg_users (
    uid TEXT PRIMARY KEY,
    mode TEXT NOT NULL DEFAULT 'Developer',
    language TEXT NOT NULL DEFAULT 'auto',
    dialog TEXT NOT NULL,
    history TEXT NOT NULL DEFAULT '[]',
    level TEXT NOT NULL DEFAULT 'beginner',
    programming_language TEXT NOT NULL DEFAULT 'Python',
    goal TEXT NOT NULL DEFAULT '',
    task_id TEXT,
    attempts INTEGER NOT NULL DEFAULT 0,
    solved TEXT NOT NULL DEFAULT '[]',
    quiz_topic TEXT,
    quiz_index INTEGER NOT NULL DEFAULT 0,
    quiz_score INTEGER NOT NULL DEFAULT 0,
    quiz_correct INTEGER NOT NULL DEFAULT 0,
    quiz_total INTEGER NOT NULL DEFAULT 0,
    saved TEXT NOT NULL DEFAULT '[]'
);
-- Telegram retries the same update if the webhook response was lost.
CREATE TABLE IF NOT EXISTS tg_updates (
    id TEXT PRIMARY KEY,
    created_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS tg_updates_age ON tg_updates(created_at);
