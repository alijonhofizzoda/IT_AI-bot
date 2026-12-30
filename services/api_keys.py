"""Individual API keys and persistent quotas. Raw keys are never stored."""
from contextlib import contextmanager
import hashlib
import secrets
import sqlite3
import time
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / 'data' / 'api_clients.sqlite3'


def key_hash(key):
    return hashlib.sha256(key.encode()).hexdigest()


class ClientRegistry:
    def __init__(self, path=DB_PATH, per_minute=5, per_day=100, clock=time.time):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.per_minute = per_minute
        self.per_day = per_day
        self.clock = clock
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS clients (
                    id INTEGER PRIMARY KEY, label TEXT NOT NULL,
                    digest TEXT UNIQUE NOT NULL, active INTEGER NOT NULL DEFAULT 1
                );
                CREATE TABLE IF NOT EXISTS usage (
                    digest TEXT PRIMARY KEY, minute INTEGER NOT NULL,
                    minute_count INTEGER NOT NULL, day INTEGER NOT NULL,
                    day_count INTEGER NOT NULL
                );
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        try:
            with db:
                yield db
        finally:
            db.close()

    def create(self, label):
        label = label.strip()
        if not label or len(label) > 64 or not label.isprintable():
            raise ValueError('Label must be 1-64 printable characters')
        key = secrets.token_urlsafe(32)
        with self.connect() as db:
            row = db.execute('INSERT INTO clients(label, digest) VALUES (?, ?)',
                             (label, key_hash(key)))
            return row.lastrowid, key

    def list_clients(self):
        with self.connect() as db:
            return db.execute('SELECT id, label, active FROM clients ORDER BY id').fetchall()

    def revoke(self, client_id):
        with self.connect() as db:
            row = db.execute('UPDATE clients SET active=0 WHERE id=? AND active=1',
                             (client_id,))
            return row.rowcount == 1

    def authenticate(self, key):
        digest = key_hash(key)
        with self.connect() as db:
            row = db.execute('SELECT active FROM clients WHERE digest=?',
                             (digest,)).fetchone()
        return digest if row and row[0] else None

    def reserve(self, digest, owner=False):
        """Return (allowed, retry_seconds); None means revoked/unknown."""
        now = int(self.clock())
        minute, day = now // 60, now // 86400
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if not owner:
                row = db.execute('SELECT active FROM clients WHERE digest=?',
                                 (digest,)).fetchone()
                if not row or not row[0]:
                    return None, 0
            row = db.execute(
                'SELECT minute, minute_count, day, day_count FROM usage WHERE digest=?',
                (digest,)
            ).fetchone()
            minute_count = row[1] if row and row[0] == minute else 0
            day_count = row[3] if row and row[2] == day else 0
            if day_count >= self.per_day:
                return False, (day + 1) * 86400 - now
            if minute_count >= self.per_minute:
                return False, (minute + 1) * 60 - now
            db.execute("""
                INSERT INTO usage VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(digest) DO UPDATE SET
                    minute=excluded.minute, minute_count=excluded.minute_count,
                    day=excluded.day, day_count=excluded.day_count
                """, (digest, minute, minute_count + 1, day, day_count + 1))
            return True, 0
