# utils/storage.py
"""
Модуль для работы с базой данных SQLite
Хранит соответствия message_id и информацию о первых контактах
"""
import sqlite3
from datetime import datetime, timezone
from .config import DB_PATH
from .logger import log_event


def init_db():
    """Инициализация базы данных и создание таблиц"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Таблица соответствий: group_message_id → user_id
    c.execute('''
        CREATE TABLE IF NOT EXISTS message_map (
            group_msg_id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL
        )
    ''')
    
    # Таблица первых контактов
    c.execute('''
        CREATE TABLE IF NOT EXISTS first_contact (
            user_id INTEGER PRIMARY KEY,
            timestamp TEXT,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            profile_url TEXT,
            phone TEXT,
            external_user_id TEXT,
            company_id TEXT,
            company_name TEXT
        )
    ''')
    
    # Миграции: добавляем новые колонки если их нет
    try:
        c.execute("ALTER TABLE first_contact ADD COLUMN external_user_id TEXT")
        print("[DB] Добавлена колонка external_user_id")
    except sqlite3.OperationalError:
        pass  # Колонка уже существует
    
    try:
        c.execute("ALTER TABLE first_contact ADD COLUMN company_id TEXT")
        print("[DB] Добавлена колонка company_id")
    except sqlite3.OperationalError:
        pass
    
    try:
        c.execute("ALTER TABLE first_contact ADD COLUMN company_name TEXT")
        print("[DB] Добавлена колонка company_name")
    except sqlite3.OperationalError:
        pass
    
    conn.commit()
    conn.close()
    print("[DB] База инициализирована")


def set_mapping(group_msg_id: int, user_id: int):
    """Сохранение соответствия group_message_id → user_id"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "INSERT OR REPLACE INTO message_map (group_msg_id, user_id) VALUES (?, ?)",
        (group_msg_id, user_id)
    )
    conn.commit()
    conn.close()


def get_user_id(group_msg_id: int) -> int | None:
    """Получение user_id по group_message_id"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT user_id FROM message_map WHERE group_msg_id = ?", (group_msg_id,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None


def get_last_group_message_id(user_id: int) -> int | None:
    """Получение последнего group_message_id для пользователя"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "SELECT group_msg_id FROM message_map WHERE user_id = ? ORDER BY group_msg_id DESC LIMIT 1",
        (user_id,)
    )
    row = c.fetchone()
    conn.close()
    return row[0] if row else None


def log_first_contact(user, phone: str = None):
    """Логирование первого контакта пользователя (без company данных)"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    profile = f"https://t.me/{user.username}" if user.username else "отсутствует"
    c.execute('''
        INSERT OR REPLACE INTO first_contact
        (user_id, timestamp, username, first_name, last_name, profile_url, phone)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (
        user.id,
        datetime.now(timezone.utc).isoformat(),
        user.username or "",
        user.first_name or "",
        user.last_name or "",
        profile,
        phone or ""
    ))
    conn.commit()
    conn.close()
    log_event(f"Первый контакт: {user.id}")


def save_user_with_company_data(
    user_id: int,
    username: str,
    first_name: str,
    last_name: str,
    profile_url: str,
    external_user_id: str,
    company_id: str,
    company_name: str
):
    """Сохранение данных пользователя с информацией о компании"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        INSERT OR REPLACE INTO first_contact 
        (user_id, timestamp, username, first_name, last_name, profile_url, external_user_id, company_id, company_name)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        user_id,
        datetime.now(timezone.utc).isoformat(),
        username or "",
        first_name or "",
        last_name or "",
        profile_url,
        external_user_id,
        company_id,
        company_name
    ))
    conn.commit()
    conn.close()


def get_user_company_data(user_id: int) -> tuple[bool, str | None, str | None, str | None]:
    """
    Получение данных о компании пользователя
    Возвращает: (is_first_contact, external_user_id, company_id, company_name)
    """
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "SELECT external_user_id, company_id, company_name FROM first_contact WHERE user_id = ?",
        (user_id,)
    )
    row = c.fetchone()
    conn.close()
    
    is_first = row is None
    external_user_id = row[0] if row and row[0] else None
    company_id = row[1] if row and row[1] else None
    company_name = row[2] if row and row[2] else None
    
    return is_first, external_user_id, company_id, company_name


def update_phone(user_id: int, phone: str):
    """Обновление номера телефона пользователя"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE first_contact SET phone = ? WHERE user_id = ?", (phone, user_id))
    conn.commit()
    conn.close()
