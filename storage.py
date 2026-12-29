
import sqlite3
from datetime import datetime

DB_NAME = "agentshield.db"


def initialize_database():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS security_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            event_type TEXT,
            action TEXT,
            decision TEXT,
            risk_level TEXT,
            reason TEXT
        )
    """)

    conn.commit()
    conn.close()


def save_event(event_type, action, decision, risk_level, reason):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO security_events
        (timestamp, event_type, action, decision, risk_level, reason)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().isoformat(timespec="seconds"),
        event_type,
        action,
        decision,
        risk_level,
        reason
    ))

    conn.commit()
    conn.close()


def get_all_events():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM security_events ORDER BY id DESC")
    events = cursor.fetchall()

    conn.close()
    return events
