import sqlite3
from datetime import datetime
from typing import Optional

DB_PATH: str | None = None


def init(db_path: str):
    global DB_PATH
    DB_PATH = db_path
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS message_map (
            group_msg_id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS first_contact (
            user_id INTEGER PRIMARY KEY,
            timestamp TEXT,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            profile_url TEXT,
            phone TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS service_payloads (
            user_id INTEGER PRIMARY KEY,
            payload TEXT
        )
    ''')
    conn.commit()
    conn.close()


def set_mapping(group_msg_id: int, user_id: int):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO message_map (group_msg_id, user_id) VALUES (?, ?)", (group_msg_id, user_id))
    conn.commit()
    conn.close()


def get_user_id(group_msg_id: int) -> Optional[int]:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT user_id FROM message_map WHERE group_msg_id = ?", (group_msg_id,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None


def get_last_group_message_id(user_id: int) -> Optional[int]:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT group_msg_id FROM message_map WHERE user_id = ? ORDER BY group_msg_id DESC LIMIT 1", (user_id,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None


def set_service_payload(user_id: int, payload: str):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO service_payloads (user_id, payload) VALUES (?, ?)", (user_id, payload))
    conn.commit()
    conn.close()


def get_service_payload(user_id: int) -> Optional[str]:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT payload FROM service_payloads WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None


def log_first_contact(user, phone: str = None):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    profile = f"https://t.me/{user.username}" if user.username else "отсутствует"
    c.execute('''
        INSERT OR REPLACE INTO first_contact
        (user_id, timestamp, username, first_name, last_name, profile_url, phone)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (
        user.id,
        datetime.utcnow().isoformat(),
        user.username or "",
        user.first_name or "",
        user.last_name or "",
        profile,
        phone or ""
    ))
    conn.commit()
    conn.close()
