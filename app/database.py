import sqlite3

DB_NAME = "linkplease.db"


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS rules (
            rule_id TEXT PRIMARY KEY,
            keyword TEXT NOT NULL,
            dm_message TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            event_id TEXT PRIMARY KEY
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS dm_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rule_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            comment_id TEXT NOT NULL,
            message TEXT NOT NULL,
            status TEXT NOT NULL,
            dm_id TEXT,
            attempts INTEGER DEFAULT 0
        )
    """)

    conn.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_dm_rule_user
        ON dm_records(rule_id, user_id)
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS stats (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            duplicates_blocked INTEGER DEFAULT 0
        )
    """)

    conn.execute("""
        INSERT OR IGNORE INTO stats (id, duplicates_blocked)
        VALUES (1, 0)
    """)

    conn.commit()
    conn.close()