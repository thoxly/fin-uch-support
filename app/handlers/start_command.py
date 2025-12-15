# handlers/start_command.py
"""
Обработчик команды /start
Парсит параметры deep link и сохраняет данные о компании
"""
from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram import Bot

from utils.config import WELCOME_TEXT, GROUP_ID
from utils.parsing import parse_start_args
from utils.storage import save_user_with_company_data
from utils.logger import log_event, log_error


router = Router()


@router.message(CommandStart())
async def handle_start_command(message: Message, bot: Bot):
    """
    Обработка команды /start
    
    Принимает параметры в формате: /start user123_company456_CompanyName
    Сохраняет данные в БД и отправляет уведомление в группу поддержки
    """
    # Получаем аргументы после /start
    start_args = message.text.split(maxsplit=1)[1] if len(message.text.split()) > 1 else None
    await _process_start_payload(message, bot, start_args)


@router.message(F.chat.type == "private")
async def handle_start_payload_without_slash(message: Message, bot: Bot):
    """
    Обработка случая, когда payload deep link приходит без префикса `/start`.
    Иногда Telegram не отправляет команду автоматически — в таком случае клиент
    может открыть чат и прислать только строку `uid=...&cid=...&cname=...`.
    """
    text = (message.text or "").strip()
    # Не вмешиваемся в нормальные /start команды
    if not text or text.startswith("/start"):
        return

    # Простейшая эвристика для распознавания payload: наличие ключей uid/cid/cname
    if any(k in text for k in ("uid=", "cid=", "cname=", "user", "company")):
        await _process_start_payload(message, bot, text)


async def _process_start_payload(message: Message, bot: Bot, start_args: str | None):
    """Вынесенная логика обработки параметров /start и их сохранения"""
    # Всегда отправляем приветствие (если это первый контакт логика внутри storage)
    try:
        if start_args:
            # Логируем полученные данные
            log_event(f"Пользователь {message.from_user.id} запустил бота с параметром: {start_args}")

            try:
                # Парсим параметры
                parsed = parse_start_args(start_args)
                external_user_id = parsed['external_user_id']
                company_id = parsed['company_id']
                company_name = parsed['company_name']

                # Сохраняем в базу
                profile_url = f"https://t.me/{message.from_user.username}" if message.from_user.username else "отсутствует"

                save_user_with_company_data(
                    user_id=message.from_user.id,
                    username=message.from_user.username or "",
                    first_name=message.from_user.first_name or "",
                    last_name=message.from_user.last_name or "",
                    profile_url=profile_url,
                    external_user_id=external_user_id or "",
                    company_id=company_id or "",
                    company_name=company_name or ""
                )

                log_event(
                    f"Сохранены данные deep link: user={external_user_id}, "
                    f"company={company_id}, name={company_name}"
                )

                # 🆕 Отправляем уведомление в группу (как требует ТЗ)
                username_display = f"@{message.from_user.username}" if message.from_user.username else "нет"
                full_name = message.from_user.full_name or "нет имени"

                notification_text = (
                    f"🆕 <b>Новый контакт</b>\n\n"
                    f"<b>Telegram User ID:</b> {message.from_user.id}\n"
                    f"<b>Username:</b> {username_display}\n"
                    f"<b>Имя:</b> {full_name}\n"
                    f"<b>Профиль:</b> {profile_url}\n"
                )

                if external_user_id:
                    notification_text += f"<b>External User ID:</b> {external_user_id}\n"
                if company_id:
                    notification_text += f"<b>Company ID:</b> {company_id}\n"
                if company_name:
                    notification_text += f"<b>Компания:</b> {company_name}\n"

                await bot.send_message(
                    chat_id=GROUP_ID,
                    text=notification_text,
                    disable_web_page_preview=True
                )

                log_event(f"Отправлено уведомление в группу о новом контакте: {message.from_user.id}")

            except Exception as e:
                log_error(f"Ошибка обработки /start с параметрами: {e}")

    finally:
        # Отправляем приветствие пользователю — если уже был контакт, storage сам это отработает
        try:
            await message.answer(WELCOME_TEXT)
        except Exception:
            pass
