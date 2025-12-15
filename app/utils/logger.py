# utils/logger.py
"""
Модуль логирования событий в файл events.log
"""
from datetime import datetime
from .config import LOG_FILE


def log_event(msg: str):
    """Логирование информационных событий"""
    timestamp = datetime.now().isoformat()
    log_message = f"{timestamp} | INFO | {msg}\n"
    print(f"[ЛОГ] {msg}")
    
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(log_message)


def log_error(msg: str):
    """Логирование ошибок"""
    timestamp = datetime.now().isoformat()
    log_message = f"{timestamp} | ERROR | {msg}\n"
    print(f"[ОШИБКА] {msg}")
    
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(log_message)
