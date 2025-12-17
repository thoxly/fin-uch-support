import os
from datetime import datetime

LOG_FILENAME = "events.log"


def init_logger(log_dir: str):
    os.makedirs(log_dir, exist_ok=True)
    path = os.path.join(log_dir, LOG_FILENAME)
    try:
        with open(path, "a", encoding="utf-8"):
            pass
    except Exception:
        pass


def _write_log(log_dir: str, level: str, msg: str):
    try:
        path = os.path.join(log_dir, LOG_FILENAME)
        timestamp = datetime.now().isoformat()
        line = f"{timestamp} | {level} | {msg}\n"
        with open(path, "a", encoding="utf-8") as f:
            f.write(line)
        print(f"[{level}] {msg}")
    except Exception as e:
        print(f"[LOGGING ERROR] {e} | original: {msg}")


def log_event(msg: str, log_dir: str = None):
    level = "INCOMING"
    _write_log(log_dir or os.getcwd(), level, msg)


def log_forward(msg: str, log_dir: str = None):
    level = "FORWARD"
    _write_log(log_dir or os.getcwd(), level, msg)


def log_reply(msg: str, log_dir: str = None):
    level = "REPLY"
    _write_log(log_dir or os.getcwd(), level, msg)


def log_error(msg: str, log_dir: str = None):
    level = "ERROR"
    _write_log(log_dir or os.getcwd(), level, msg)
