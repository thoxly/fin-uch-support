# handlers/user_messages.py
"""
Обработчики сообщений от пользователей
Пересылка в группу с метаданными + обработка редактирований и контактов
"""
from aiogram import Router, F, Bot
from aiogram.types import Message
from aiogram.enums import ParseMode, ContentType

from utils.config import WELCOME_TEXT, GROUP_ID
from utils.storage import (
    get_user_company_data,
    log_first_contact,
    set_mapping,
    get_last_group_message_id,
    update_phone
)
from utils.logger import log_event, log_error


router = Router()


@router.message(F.chat.type == "private", F.content_type != ContentType.CONTACT)
async def handle_private_message(message: Message, bot: Bot):
    """
    Обработка сообщений от пользователей в приватном чате
    
    1. Проверяет первый ли это контакт
    2. Пересылает сообщение в группу
    3. Добавляет метаданные (user_id, company_id, company_name)
    4. Сохраняет соответствие message_id
    """
    user = message.from_user
    user_id = user.id

    # Проверка первого контакта и получение данных о компании
    is_first, external_user_id, company_id, company_name = get_user_company_data(user_id)

    if is_first:
        log_first_contact(user)
        await message.answer(WELCOME_TEXT)
        print(external_user_id,user_id,company_id,company_name)
    # Пересылаем сообщение в группу
    try:
        forwarded = await message.forward(chat_id=GROUP_ID)
    except Exception as e:
        log_error(f"Failed to forward from {user_id}: {e}")
        return

    # Формируем метаданные пользователя
    username = user.username
    name = user.full_name.strip()
    display_name = f"@{username}" if username else name
    profile = f"https://t.me/{username}" if username else "отсутствует"
    
    # Формируем caption с данными о компании
    caption = (
        f"<b>Заявка от:</b> {display_name} (Telegram ID: {user_id})\n"
        f"<b>Профиль:</b> {profile}"
    )
    
    if external_user_id:
        caption += f"\n<b>User ID:</b> {external_user_id}"
    else:
        caption += f"\n<b>User ID:</b> <i>не указан</i>"
    
    if company_id:
        caption += f"\n<b>Company ID:</b> {company_id}"
    else:
        caption += f"\n<b>Company ID:</b> <i>не указан</i>"
    
    if company_name:
        caption += f"\n<b>Компания:</b> {company_name}"
    else:
        caption += f"\n<b>Компания:</b> <i>не указана</i>"

    # Отправляем сервисное сообщение с метаданными
    try:
        await bot.send_message(
            chat_id=GROUP_ID,
            text=caption,
            reply_to_message_id=forwarded.message_id,
            disable_web_page_preview=True
        )
    except Exception as e:
        log_error(f"Caption failed: {e}")

    # Сохраняем соответствие group_message_id → user_id
    set_mapping(forwarded.message_id, user_id)
    log_event(f"Forwarded {user_id} → {forwarded.message_id}")


@router.edited_message(F.chat.type == "private")
async def handle_edited_private_message(message: Message, bot: Bot):
    """
    Обработка отредактированных сообщений от пользователей
    Пересылает в группу с пометкой "отредактировано"
    """
    user = message.from_user
    user_id = user.id

    # Находим оригинальное сообщение в группе
    original_msg_id = get_last_group_message_id(user_id)

    # Пересылаем отредактированное сообщение
    try:
        forwarded = await message.forward(chat_id=GROUP_ID)
    except Exception as e:
        log_error(f"Failed to forward edited from {user_id}: {e}")
        return

    # Подпись с пометкой "отредактировано"
    username = user.username
    name = user.full_name.strip()
    display_name = f"@{username}" if username else name
    profile = f"https://t.me/{username}" if username else "отсутствует"
    
    caption = (
        f"<b>Отредактировано:</b> {display_name} (ID: {user_id})\n"
        f"<b>Профиль:</b> {profile}\n"
        f"<i>Отредактированное сообщение</i>"
    )

    try:
        await bot.send_message(
            chat_id=GROUP_ID,
            text=caption,
            reply_to_message_id=original_msg_id or forwarded.message_id,
            disable_web_page_preview=True,
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        log_error(f"Edited caption failed: {e}")

    # Сохраняем соответствие
    set_mapping(forwarded.message_id, user_id)
    log_event(f"Edited message forwarded {user_id} → {forwarded.message_id} (orig: {original_msg_id})")


@router.message(F.chat.type == "private", F.content_type == ContentType.CONTACT)
async def handle_contact(message: Message):
    """
    Обработка контакта (номера телефона)
    Сохраняет телефон пользователя в БД
    """
    contact = message.contact
    if contact.user_id != message.from_user.id:
        return
    
    phone = contact.phone_number
    update_phone(contact.user_id, phone)
    log_event(f"Phone updated: {contact.user_id} → {phone}")
