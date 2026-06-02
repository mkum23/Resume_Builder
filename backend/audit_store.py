import sqlite3
from datetime import datetime

DB_PATH = "audit.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS audit_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        user TEXT,
        overall_score INTEGER,
        recommendation TEXT
    )
    """)
    conn.commit()
    conn.close()

def log_event(user: str, overall_score: int, recommendation: str):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO audit_log (timestamp, user, overall_score, recommendation) VALUES (?, ?, ?, ?)",
        (datetime.utcnow().isoformat(), user, overall_score, recommendation)
    )
    conn.commit()
    conn.close()

def list_events(limit: int = 50):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, timestamp, user, overall_score, recommendation FROM audit_log ORDER BY id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    return rows