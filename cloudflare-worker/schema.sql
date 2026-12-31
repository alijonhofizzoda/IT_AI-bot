-- Only hashed access keys and counters. No user code, question, or chat tables.
CREATE TABLE IF NOT EXISTS clients (
    hash TEXT PRIMARY KEY CHECK (length(hash)=64),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1)),
    day INTEGER NOT NULL DEFAULT -1,
    day_count INTEGER NOT NULL DEFAULT 0,
    minute INTEGER NOT NULL DEFAULT -1,
    minute_count INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS server_gate (
    id INTEGER PRIMARY KEY CHECK (id=1),
    day INTEGER NOT NULL DEFAULT -1,
    day_count INTEGER NOT NULL DEFAULT 0,
    lease_id TEXT,
    lease_until INTEGER NOT NULL DEFAULT 0
);
INSERT OR IGNORE INTO server_gate (id) VALUES (1);
