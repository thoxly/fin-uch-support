# handlers/group_replies.py
"""
Обработчик ответов из группы поддержки
Пересылает сообщения от операторов пользователям
"""
from aiogram import Router, F, Bot
from aiogram.types import Message
from aiogram.enums import ContentType

from utils.config import GROUP_ID
from utils.storage import get_user_id
from utils.logger import log_event, log_error


router = Router()


@router.message(F.chat.id == GROUP_ID, F.reply_to_message)
async def handle_group_reply(message: Message, bot: Bot):
    """
    Обработка ответов из группы поддержки
    
    1. Проверяет, что это reply
    2. Находит пользователя по message_id
    3. Пересылает ответ пользователю
    4. Обрабатывает ошибки доставки
    """
    reply_to = message.reply_to_message
    
    # Находим user_id по group_message_id
    user_id = get_user_id(reply_to.message_id)
    
    if not user_id:
        await bot.send_message(
            GROUP_ID,
            "❌ Не удалось определить адресата. Сообщение не отправлено."
        )
        log_error(f"No mapping for {reply_to.message_id}")
        return

    # Пересылаем ответ пользователю в зависимости от типа контента
    try:
        if message.content_type == ContentType.TEXT:
            await bot.send_message(
                chat_id=user_id,
                text=message.html_text,
                reply_markup=message.reply_markup
            )
        elif message.content_type == ContentType.PHOTO:
            await bot.send_photo(
                chat_id=user_id,
                photo=message.photo[-1].file_id,
                caption=message.caption,
                reply_markup=message.reply_markup
            )
        elif message.content_type == ContentType.VIDEO:
            await bot.send_video(
                chat_id=user_id,
                video=message.video.file_id,
                caption=message.caption,
                reply_markup=message.reply_markup
            )
        elif message.content_type == ContentType.DOCUMENT:
            await bot.send_document(
                chat_id=user_id,
                document=message.document.file_id,
                caption=message.caption,
                reply_markup=message.reply_markup
            )
        elif message.content_type == ContentType.VOICE:
            await bot.send_voice(
                chat_id=user_id,
                voice=message.voice.file_id
            )
        elif message.content_type == ContentType.AUDIO:
            await bot.send_audio(
                chat_id=user_id,
                audio=message.audio.file_id
            )
        elif message.content_type == ContentType.STICKER:
            await bot.send_sticker(
                chat_id=user_id,
                sticker=message.sticker.file_id
            )
        else:
            await bot.send_message(
                chat_id=user_id,
                text="Сообщение получено."
            )
        
        log_event(f"Reply sent to {user_id}")
        
    except Exception as e:
        # Обработка ошибок (например, пользователь заблокировал бота)
        error_msg = f"❌ Не удалось доставить ответ пользователю (ID: {user_id})\n\nОшибка: {str(e)}"
        await bot.send_message(
            GROUP_ID,
            error_msg,
            reply_to_message_id=message.message_id
        )
        log_error(f"Delivery failed to {user_id}: {e}")
