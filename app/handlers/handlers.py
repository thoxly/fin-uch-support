from aiogram import types, F
from aiogram.enums import ParseMode, ContentType
from urllib.parse import unquote_plus
import re


def register_handlers(dp, bot, storage, logger, log_dir, group_id):
    # private message
    async def _handle_private(message: types.Message):
        user = message.from_user
        user_id = user.id

        # Проверка первого контакта
        conn_is_first = False
        try:
            # проверяем в БД
            # Используем storage.log_first_contact to write if needed
            # Проверка: есть ли запись в first_contact
            # simplest: try select 1
            import sqlite3
            conn = sqlite3.connect(storage.DB_PATH) if hasattr(storage, 'DB_PATH') and getattr(storage, 'DB_PATH') else None
        except Exception:
            conn = None

        # fallback: use storage.get_service_payload to determine first contact not available; we'll rely on storage.log_first_contact when needed
        # Проверим в DB via get_last_group_message_id existence
        try:
            import sqlite3
            db = storage
            # determine first by checking if user exists in first_contact table
            # Since storage doesn't expose a direct check, we'll attempt to insert only if not exists via storage.log_first_contact
        except Exception:
            pass

        # For simplicity, treat every contact as first if not present in service_payloads
        # (the original logic used first_contact table; we'll try to reuse storage.log_first_contact safely)
        # Реальная проверка:
        is_first = False
        try:
            # try to detect first by using get_last_group_message_id
            last = storage.get_last_group_message_id(user_id)
            is_first = last is None
        except Exception:
            is_first = False

        # Если пользователь прислал команду /start — обработаем payload и не форвардим
        if message.content_type == ContentType.TEXT and message.text:
            text_stripped = message.text.strip()
            if text_stripped.startswith('/start'):
                m = re.match(r'^/start(?:@[\s\S]*?)?(?:\s+(.+))?$', text_stripped)
                payload = m.group(1) if m and m.group(1) else ''
                logger.log_event(f"/start payload raw: '{payload}'", log_dir)

                parsed_user_id = None
                if payload:
                    decoded = unquote_plus(payload)
                    if '=' in decoded:
                        try:
                            kv = dict(pair.split('=', 1) for pair in decoded.split('&') if '=' in pair)
                            parsed_user_id = kv.get('user_id') or kv.get('userid') or kv.get('id')
                        except Exception:
                            parsed_user_id = None
                    else:
                        if decoded.isdigit():
                            parsed_user_id = decoded

                    if parsed_user_id:
                        logger.log_event(f"Parsed user_id from payload: {parsed_user_id}", log_dir)
                        try:
                            storage.set_service_payload(user.id, parsed_user_id)
                            logger.log_event(f"Service payload saved for {user.id}: {parsed_user_id}", log_dir)
                        except Exception as e:
                            logger.log_error(f"Failed to save service payload: {e}", log_dir)

                if is_first:
                    storage.log_first_contact(user)
                await message.answer("Добрый день!\nНапишите ваш запрос, можно голосовое или любой формат.\nМы свяжемся с вами в ближайшее время.")
                return

        if is_first:
            storage.log_first_contact(user)
            await message.answer("Добрый день!\nНапишите ваш запрос, можно голосовое или любой формат.\nМы свяжемся с вами в ближайшее время.")

        try:
            forwarded = await message.forward(chat_id=group_id)
        except Exception as e:
            logger.log_error(f"Failed to forward from {user_id}: {e}", log_dir)
            return

        username = user.username
        name = user.full_name.strip()
        display_name = f"@{username}" if username else name
        profile = f"https://t.me/{username}" if username else "отсутствует"
        service_payload = storage.get_service_payload(user_id)
        if service_payload:
            user_id_line = f"user_id={service_payload}"
        else:
            user_id_line = f"<b>user_id:</b> {user_id}"

        caption = (
            f"<b>Заявка от:</b> {display_name}\n"
            f"{user_id_line}\n"
            f"<b>Профиль:</b> {profile}"
        )

        try:
            await bot.send_message(chat_id=group_id, text=caption, reply_to_message_id=forwarded.message_id, disable_web_page_preview=True)
        except Exception as e:
            logger.log_error(f"Caption failed: {e}", log_dir)

        storage.set_mapping(forwarded.message_id, user_id)
        logger.log_forward(f"Forwarded {user_id} → {forwarded.message_id}", log_dir)

    # edited private
    async def _handle_edited_private(message: types.Message):
        user = message.from_user
        user_id = user.id
        original_msg_id = storage.get_last_group_message_id(user_id)
        try:
            forwarded = await message.forward(chat_id=group_id)
        except Exception as e:
            logger.log_error(f"Failed to forward edited from {user_id}: {e}", log_dir)
            return

        username = user.username
        name = user.full_name.strip()
        display_name = f"@{username}" if username else name
        profile = f"https://t.me/{username}" if username else "отсутствует"
        service_payload = storage.get_service_payload(user_id)
        if service_payload:
            user_id_line = f"user_id={service_payload}"
        else:
            user_id_line = f"<b>user_id:</b> {user_id}"

        caption = (
            f"<b>Отредактированно:</b> {display_name}\n"
            f"{user_id_line}\n"
            f"<b>Профиль:</b> {profile}\n"
            f"<i>Отредактированное сообщение</i>"
        )

        try:
            await bot.send_message(chat_id=group_id, text=caption, reply_to_message_id=original_msg_id or forwarded.message_id, disable_web_page_preview=True, parse_mode=ParseMode.HTML)
        except Exception as e:
            logger.log_error(f"Edited caption failed: {e}", log_dir)

        storage.set_mapping(forwarded.message_id, user_id)
        logger.log_forward(f"Edited message forwarded {user_id} → {forwarded.message_id} (orig: {original_msg_id})", log_dir)

    # group replies
    async def _handle_group_reply(message: types.Message):
        reply_to = message.reply_to_message
        user_id = storage.get_user_id(reply_to.message_id)
        if not user_id:
            user_hint = (
                "Не удалось определить адресата для ответа.\n"
                "Убедитесь, что вы отвечаете (reply) на ПЕРЕСЛАННОЕ сообщение пользователя,\n"
                "а не на служебный текст бота (""Заявка от"" или другие подписи)."
            )
            await bot.send_message(group_id, user_hint, reply_to_message_id=reply_to.message_id)
            logger.log_error(f"No mapping for {reply_to.message_id}", log_dir)
            return

        try:
            if message.content_type == ContentType.TEXT:
                await bot.send_message(chat_id=user_id, text=message.html_text, reply_markup=message.reply_markup)
            elif message.content_type == ContentType.PHOTO:
                await bot.send_photo(chat_id=user_id, photo=message.photo[-1].file_id, caption=message.caption, reply_markup=message.reply_markup)
            elif message.content_type == ContentType.VIDEO:
                await bot.send_video(chat_id=user_id, video=message.video.file_id, caption=message.caption, reply_markup=message.reply_markup)
            elif message.content_type == ContentType.DOCUMENT:
                await bot.send_document(chat_id=user_id, document=message.document.file_id, caption=message.caption, reply_markup=message.reply_markup)
            elif message.content_type == ContentType.VOICE:
                await bot.send_voice(chat_id=user_id, voice=message.voice.file_id)
            elif message.content_type == ContentType.AUDIO:
                await bot.send_audio(chat_id=user_id, audio=message.audio.file_id)
            elif message.content_type == ContentType.STICKER:
                await bot.send_sticker(chat_id=user_id, sticker=message.sticker.file_id)
            else:
                await bot.send_message(chat_id=user_id, text="Сообщение получено.")
            logger.log_reply(f"Reply sent to {user_id}", log_dir)
        except Exception as e:
            exc_text = str(e)
            error_msg = (
                f"Не удалось доставить ответ пользователю (ID: {user_id}).\n"
                f"Ошибка: {exc_text}\n"
                "Возможные причины: пользователь заблокировал бота, недоступен, или бот не имеет прав."
            )
            # отправляем разъяснение в группу, чтобы оператор увидел причину
            await bot.send_message(group_id, error_msg, reply_to_message_id=message.message_id)
            logger.log_error(f"Delivery failed to {user_id}: {exc_text}", log_dir)

    # contact
    async def _handle_contact(message: types.Message):
        contact = message.contact
        if contact.user_id != message.from_user.id:
            return
        phone = contact.phone_number
        try:
            import sqlite3
            conn = sqlite3.connect(storage.DB_PATH) if hasattr(storage, 'DB_PATH') and getattr(storage, 'DB_PATH') else None
        except Exception:
            conn = None
        # update
        try:
            # update first_contact phone
            conn = sqlite3.connect(storage.DB_PATH)
            c = conn.cursor()
            c.execute("UPDATE first_contact SET phone = ? WHERE user_id = ?", (phone, contact.user_id))
            conn.commit()
            conn.close()
            logger.log_event(f"Phone updated: {contact.user_id} → {phone}", log_dir)
        except Exception as e:
            logger.log_error(f"Failed to update phone: {e}", log_dir)

    # register handlers using dp.register
    dp.message.register(_handle_private, F.chat.type == "private")
    dp.edited_message.register(_handle_edited_private, F.chat.type == "private")
    dp.message.register(_handle_group_reply, F.chat.id == group_id, F.reply_to_message)
    dp.message.register(_handle_contact, F.chat.type == "private", F.content_type == ContentType.CONTACT)
