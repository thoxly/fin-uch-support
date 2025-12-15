# utils/config.py
"""
Конфигурация бота и загрузка переменных окружения
"""
import os
from dotenv import load_dotenv

# Загружаем .env
load_dotenv()

# === Telegram ===
BOT_TOKEN = os.getenv("BOT_TOKEN")
GROUP_ID = int(os.getenv("GROUP_ID"))

# === Директории ===
BASE_DIR = os.getcwd()
DATA_DIR = os.path.join(BASE_DIR, "data")
LOG_DIR = os.path.join(BASE_DIR, "logs")

# Создаём директории если их нет
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

# === Пути к файлам ===
DB_PATH = os.path.join(DATA_DIR, "bot.db")
LOG_FILE = os.path.join(LOG_DIR, "events.log")

# === Константы ===
WELCOME_TEXT = (
    "Добрый день!\n"
    "Напишите ваш запрос, можно голосовое или любой формат.\n"
    "Мы свяжемся с вами в ближайшее время."
)

# Вывод информации о конфигурации
print("Текущая папка:", BASE_DIR)
print("DATA_DIR:", DATA_DIR)
print("LOG_DIR:", LOG_DIR)
