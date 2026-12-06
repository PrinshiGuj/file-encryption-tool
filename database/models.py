"""SQLite database helpers (files table + activity history)."""
import sqlite3
from datetime import datetime, timedelta

DB_PATH = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS files (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    original_name TEXT NOT NULL,
    stored_name   TEXT NOT NULL UNIQUE,
    kind          TEXT NOT NULL CHECK (kind IN ('encrypted', 'decrypted')),
    size          INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS activity (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    action     TEXT NOT NULL,
    filename   TEXT,
    status     TEXT NOT NULL CHECK (status IN ('success', 'failed')),
    message    TEXT,
    ip_address TEXT,
    created_at TEXT NOT NULL
);
"""


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(path):
    global DB_PATH
    DB_PATH = path
    with _conn() as conn:
        conn.executescript(SCHEMA)


# ---------- files ----------
def add_file(original_name, stored_name, kind, size):
    with _conn() as conn:
        cur = conn.execute(
            "INSERT INTO files (original_name, stored_name, kind, size, created_at) VALUES (?,?,?,?,?)",
            (original_name, stored_name, kind, size, _now()),
        )
        return cur.lastrowid


def list_files(kind=None):
    with _conn() as conn:
        if kind:
            return conn.execute("SELECT * FROM files WHERE kind=? ORDER BY id DESC", (kind,)).fetchall()
        return conn.execute("SELECT * FROM files ORDER BY id DESC").fetchall()


def get_file(file_id):
    with _conn() as conn:
        return conn.execute("SELECT * FROM files WHERE id=?", (file_id,)).fetchone()


def delete_file(file_id):
    with _conn() as conn:
        conn.execute("DELETE FROM files WHERE id=?", (file_id,))


# ---------- activity ----------
def log_activity(action, filename, status, message="", ip_address=""):
    with _conn() as conn:
        conn.execute(
            "INSERT INTO activity (action, filename, status, message, ip_address, created_at) VALUES (?,?,?,?,?,?)",
            (action, filename, status, message, ip_address, _now()),
        )


def list_activity(limit=None, status=None, action=None):
    query, params = "SELECT * FROM activity WHERE 1=1", []
    if status:
        query += " AND status=?"
        params.append(status)
    if action:
        query += " AND action=?"
        params.append(action)
    query += " ORDER BY id DESC"
    if limit:
        query += " LIMIT ?"
        params.append(limit)
    with _conn() as conn:
        return conn.execute(query, params).fetchall()


def get_stats():
    with _conn() as conn:
        def one(query):
            return conn.execute(query).fetchone()[0]

        return {
            "encrypted_files": one("SELECT COUNT(*) FROM files WHERE kind='encrypted'"),
            "decrypted_files": one("SELECT COUNT(*) FROM files WHERE kind='decrypted'"),
            "total_activity": one("SELECT COUNT(*) FROM activity"),
            "failed": one("SELECT COUNT(*) FROM activity WHERE status='failed'"),
        }


def count_recent_failures(action, ip_address, minutes):
    """How many failed `action` attempts this IP made in the last `minutes` minutes."""
    cutoff = (datetime.now() - timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M:%S")
    with _conn() as conn:
        return conn.execute(
            "SELECT COUNT(*) FROM activity WHERE action=? AND status='failed' AND ip_address=? AND created_at>=?",
            (action, ip_address, cutoff),
        ).fetchone()[0]
