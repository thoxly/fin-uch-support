# main.py
"""
Главный файл бота поддержки
Инициализация и запуск всех компонентов
"""
import asyncio
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

# Импорты конфигурации и утилит
from utils.config import BOT_TOKEN
from utils.storage import init_db
from utils.logger import log_event

# Импорты обработчиков
from handlers import start_command, user_messages, group_replies


async def main():
    """
    Точка входа в приложение
    
    1. Инициализирует базу данных
    2. Создаёт бота и диспетчер
    3. Регистрирует роутеры обработчиков
    4. Запускает long polling
    """
    # Инициализация БД
    init_db()
    
    # Создание бота
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    # Создание диспетчера
    dp = Dispatcher()
    
    # Регистрация роутеров обработчиков
    # Порядок важен: start_command должен быть первым
    dp.include_router(start_command.router)
    dp.include_router(user_messages.router)
    dp.include_router(group_replies.router)
    
    # Логирование старта
    log_event("Bot started")
    print("🚀 Бот запущен и готов к работе!")
    
    # Запуск long polling
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())