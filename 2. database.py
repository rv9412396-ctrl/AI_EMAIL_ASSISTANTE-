import sqlite3
import json
from datetime import datetime
from typing import Optional


DB_NAME = "emails.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS emails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender TEXT NOT NULL,
            subject TEXT NOT NULL,
            body TEXT NOT NULL,
            received_at TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            analysis TEXT
        )
    """)

    conn.commit()
    conn.close()


def add_email(
    sender: str,
    subject: str,
    body: str,
    received_at: Optional[str] = None
):
    conn = get_connection()

    if received_at is None:
        received_at = datetime.now().isoformat()

    cursor = conn.execute(
        """
        INSERT INTO emails
        (sender, subject, body, received_at, is_read)
        VALUES (?, ?, ?, ?, 0)
        """,
        (sender, subject, body, received_at)
    )

    conn.commit()
    email_id = cursor.lastrowid
    conn.close()

    return email_id


def get_emails():
    conn = get_connection()

    rows = conn.execute(
        """
        SELECT *
        FROM emails
        ORDER BY datetime(received_at) DESC
        """
    ).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def get_email(email_id: int):
    conn = get_connection()

    row = conn.execute(
        "SELECT * FROM emails WHERE id = ?",
        (email_id,)
    ).fetchone()

    conn.close()

    if row is None:
        return None

    return dict(row)


def save_analysis(email_id: int, analysis: dict):
    conn = get_connection()

    conn.execute(
        """
        UPDATE emails
        SET analysis = ?, is_read = 1
        WHERE id = ?
        """,
        (json.dumps(analysis), email_id)
    )

    conn.commit()
    conn.close()


def mark_read(email_id: int):
    conn = get_connection()

    conn.execute(
        "UPDATE emails SET is_read = 1 WHERE id = ?",
        (email_id,)
    )

    conn.commit()
    conn.close()


def delete_email(email_id: int):
    conn = get_connection()

    conn.execute(
        "DELETE FROM emails WHERE id = ?",
        (email_id,)
    )

    conn.commit()
    conn.close()


def clear_database():
    conn = get_connection()

    conn.execute("DELETE FROM emails")
    conn.commit()
    conn.close()