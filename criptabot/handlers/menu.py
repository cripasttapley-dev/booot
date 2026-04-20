from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto
from telegram.ext import ContextTypes
from apps.core.models import Database
from apps.core.subscription import check_user_subscription, show_subscription_required
import logging

logger = logging.getLogger(__name__)

db = Database()


async def show_subscription_required_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, not_subscribed: list):
    await show_subscription_required(update, context, not_subscribed)


def get_main_menu_keyboard(is_admin: bool = False) -> InlineKeyboardMarkup:
    keyboard = [
        [InlineKeyboardButton("🧍 Мой профиль", callback_data="menu_profile")],
        [
            InlineKeyboardButton("🏆 Топ участников", callback_data="menu_top"),
            InlineKeyboardButton("📜 История", callback_data="menu_history")
        ],
        [InlineKeyboardButton("🔍 Поиск", callback_data="menu_search")],
        [InlineKeyboardButton("📤 Отправить репутацию", callback_data="menu_send_rep")],
        [InlineKeyboardButton("🛡️ Гарант", url="https://t.me/pandO_oll")],
    ]
    if is_admin:
        keyboard.append([InlineKeyboardButton("🛠 Админ-панель", callback_data="admin_main")])
    keyboard.append([InlineKeyboardButton("❌ Закрыть", callback_data="menu_close")])
    return InlineKeyboardMarkup(keyboard)


def get_profile_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📊 Моя статистика", callback_data="menu_stats")],
        [InlineKeyboardButton("📜 История", callback_data="menu_history")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="menu_main")]
    ])


def get_stats_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📜 История", callback_data="menu_history")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="menu_main")]
    ])


def get_top_keyboard(page: int = 0, has_next: bool = False) -> InlineKeyboardMarkup:
    buttons = []
    if page > 0:
        buttons.append(InlineKeyboardButton("◀️ Назад", callback_data=f"top_page_{page-1}"))
    if has_next:
        buttons.append(InlineKeyboardButton("▶️ Вперёд", callback_data=f"top_page_{page+1}"))
    buttons.append(InlineKeyboardButton("⬅️ Главное меню", callback_data="menu_main"))
    return InlineKeyboardMarkup([buttons] if buttons else [[InlineKeyboardButton("⬅️ Главное меню", callback_data="menu_main")]])


def get_history_keyboard(page: int = 0, total_pages: int = 1, user_id: int = None) -> InlineKeyboardMarkup:
    buttons = []
    
    # Кнопки пагинации
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton("⬅️ Назад", callback_data=f"history_page_{user_id}_{page-1}"))
    
    nav_buttons.append(InlineKeyboardButton(f"[{page+1}/{total_pages}]", callback_data="history_info"))
    
    if page < total_pages - 1:
        nav_buttons.append(InlineKeyboardButton("➡️ Вперед", callback_data=f"history_page_{user_id}_{page+1}"))
    
    if nav_buttons:
        buttons.append(nav_buttons)
    
    buttons.append([InlineKeyboardButton("⬅️ Главное меню", callback_data="menu_main")])
    
    return InlineKeyboardMarkup(buttons)


def get_history_detail_keyboard(rep_id: int, user_id: int, page: int = 0, return_to: str = "menu_main") -> InlineKeyboardMarkup:
    return_callback = f"history_page_{user_id}_{page}"
    if return_to != "menu_main":
        if return_to.startswith("found_user_"):
            return_callback += f"_{return_to}"
        elif return_to == "admin_users":
            return_callback += f"_{return_to}"
    
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📤 Поделиться", callback_data=f"share_rep_{rep_id}")],
        [InlineKeyboardButton("⬅️ К списку", callback_data=return_callback)]
    ])


def get_search_keyboard(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📄 Профиль", callback_data=f"user_profile_{user_id}"),
            InlineKeyboardButton("📊 Статистика", callback_data=f"user_stats_{user_id}")
        ],
        [
            InlineKeyboardButton("📜 История", callback_data=f"user_history_{user_id}"),
            InlineKeyboardButton("⬅️ Назад", callback_data="menu_search")
        ]
    ])


async def show_found_user(query, user_id: int):
    profile = await db.get_user_profile(user_id)
    if not profile:
        try:
            if query.message.photo:
                await query.delete_message()
                await query.message.reply_text("❌ Нет в базе.")
            else:
                await query.edit_message_text("❌ Нет в базе.")
        except:
            await query.message.reply_text("❌ Нет в базе.")
        return
    
    name = profile.get('first_name') or profile.get('username') or 'Пользователь'
    username = profile.get('username')
    reputation = profile.get('reputation', 0)
    
    text = (
        f"👤 <b>Найден пользователь</b>\n\n"
    )
    
    if username:
        text += f"👤 Имя: <a href='tg://user?id={user_id}'>{name}</a>\n"
    else:
        text += f"👤 Имя: {name}\n"
    
    text += f"⭐ Репутация: <b>{reputation}</b>"
    
    try:
        if query.message.photo:
            # Сообщение с фото - удаляем и отправляем новое текстовое
            try:
                await query.delete_message()
                await query.message.reply_text(
                    text,
                    reply_markup=get_search_keyboard(user_id),
                    parse_mode='HTML'
                )
            except Exception as e:
                logger.error(f"не удалось сменить фото: {e}")
                # Пробуем изменить caption
                await query.edit_message_caption(
                    caption=text,
                    reply_markup=get_search_keyboard(user_id),
                    parse_mode='HTML'
                )
        else:
            await query.edit_message_text(
                text,
                reply_markup=get_search_keyboard(user_id),
                parse_mode='HTML'
            )
    except Exception as e:
        logger.error(f"не показалось: {e}")
        await query.message.reply_text(
            text,
            reply_markup=get_search_keyboard(user_id),
            parse_mode='HTML'
        )


def get_settings_keyboard(settings: dict) -> InlineKeyboardMarkup:
    notifications_enabled = settings.get('notifications_enabled', 1)
    notification_type = settings.get('notification_type', 'both')
    
    # Кнопка переключения уведомлений
    notif_text = "🔔 Выключить уведомления" if notifications_enabled else "🔔 Включить уведомления"
    
    # Кнопки для типа уведомлений
    type_buttons = []
    types = [
        ('both', 'Везде'),
        ('private', 'Только в ЛС'),
        ('group', 'Только в группе'),
        ('silent', 'Тишина')
    ]
    
    for ntype, label in types:
        if ntype == notification_type:
            type_buttons.append(InlineKeyboardButton(f"✓ {label}", callback_data=f"settings_type_{ntype}"))
        else:
            type_buttons.append(InlineKeyboardButton(label, callback_data=f"settings_type_{ntype}"))
    
    keyboard = [
        [InlineKeyboardButton(notif_text, callback_data="settings_toggle_notifications")],
        type_buttons[:2],  # Первые две кнопки типа
        type_buttons[2:],  # Последние две кнопки типа
        [InlineKeyboardButton("⬅️ Назад", callback_data="menu_main")]
    ]
    
    return InlineKeyboardMarkup(keyboard)


async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    import os
    user = update.effective_user
    if not user:
        return

    # Получить или создать пользователя
    await db.get_or_create_user(user.id, user.username, user.first_name, user.last_name)
    
    is_subscribed, not_subscribed = await check_user_subscription(context.bot, user.id)
    if not is_subscribed:
        await show_subscription_required_menu(update, context, not_subscribed)
        return

    # Проверить, админ ли
    is_admin = await db.is_admin(user.id)

    text = (
        "👋 <b>Привет!</b>\n\n"
        "Выбери раздел:"
    )

    # Путь к баннеру
    banner_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "images", "ДОБРОПОЖАЛОВАТЬ.png")
    
    # Проверяем существование файла баннера
    if os.path.exists(banner_path):
        try:
            if update.message:
                with open(banner_path, 'rb') as photo:
                    await update.message.reply_photo(
                        photo=photo,
                        caption=text,
                        reply_markup=get_main_menu_keyboard(is_admin),
                        parse_mode='HTML'
                    )
            elif update.callback_query:
                with open(banner_path, 'rb') as photo:
                    await update.callback_query.message.reply_photo(
                        photo=photo,
                        caption=text,
                        reply_markup=get_main_menu_keyboard(is_admin),
                        parse_mode='HTML'
                    )
        except Exception as e:
            logger.error(f"не отправился баннер: {e}")
            # Если не получилось отправить фото, отправляем текст
            if update.message:
                await update.message.reply_text(
                    text,
                    reply_markup=get_main_menu_keyboard(is_admin),
                    parse_mode='HTML'
                )
            elif update.callback_query:
                await update.callback_query.message.reply_text(
                    text,
                    reply_markup=get_main_menu_keyboard(is_admin),
                    parse_mode='HTML'
                )
    else:
        # Если баннер не найден, отправляем только текст
        if update.message:
            await update.message.reply_text(
                text,
                reply_markup=get_main_menu_keyboard(is_admin),
                parse_mode='HTML'
            )
        elif update.callback_query:
            await update.callback_query.message.reply_text(
                text,
                reply_markup=get_main_menu_keyboard(is_admin),
                parse_mode='HTML'
            )


async def handle_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query:
        return

    await query.answer()
    user = query.from_user
    data = query.data

    # Получить или создать пользователя
    await db.get_or_create_user(user.id, user.username, user.first_name, user.last_name)
    
    # Проверяем подписку на обязательные группы (кроме проверки подписки и закрытия)
    if data not in ["check_subscription", "menu_close"]:
        is_subscribed, not_subscribed = await check_user_subscription(context.bot, user.id)
        if not is_subscribed:
            # Показываем сообщение с требованием подписки
            await show_subscription_required_menu(update, context, not_subscribed)
            return

    if data == "menu_main":
        # Сбросить флаг поиска при возврате в главное меню
        context.user_data['waiting_for_search'] = False
        is_admin = await db.is_admin(user.id)
        
        text = (
            "👋 <b>Привет!</b>\n\n"
            "Выбери раздел:"
        )
        
        # Путь к баннеру
        import os
        banner_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "images", "ДОБРОПОЖАЛОВАТЬ.png")
        
        # Проверяем существование файла баннера
        if os.path.exists(banner_path):
            try:
                # Удаляем старое сообщение и отправляем новое с баннером
                try:
                    await query.delete_message()
                    with open(banner_path, 'rb') as photo:
                        await query.message.reply_photo(
                            photo=photo,
                            caption=text,
                            reply_markup=get_main_menu_keyboard(is_admin),
                            parse_mode='HTML'
                        )
                except Exception as e:
                    logger.error(f"не сменилось: {e}")
                    # Если не получилось удалить, пробуем изменить медиа
                    try:
                        from telegram import InputMediaPhoto
                        with open(banner_path, 'rb') as photo:
                            await query.edit_message_media(
                                media=InputMediaPhoto(
                                    media=photo,
                                    caption=text,
                                    parse_mode='HTML'
                                ),
                                reply_markup=get_main_menu_keyboard(is_admin)
                            )
                    except Exception as e2:
                        logger.error(f"не изменилось: {e2}")
                        # Если и это не получилось, пробуем изменить caption
                        try:
                            await query.edit_message_caption(
                                caption=text,
                                reply_markup=get_main_menu_keyboard(is_admin),
                                parse_mode='HTML'
                            )
                        except:
                            # Если и это не получилось, отправляем новое сообщение
                            with open(banner_path, 'rb') as photo:
                                await query.message.reply_photo(
                                    photo=photo,
                                    caption=text,
                                    reply_markup=get_main_menu_keyboard(is_admin),
                                    parse_mode='HTML'
                                )
            except Exception as e:
                logger.error(f"не отправился баннер: {e}")
                # Если не получилось отправить фото, отправляем текст
                try:
                    if query.message.photo:
                        await query.delete_message()
                        await query.message.reply_text(
                            text,
                            reply_markup=get_main_menu_keyboard(is_admin),
                            parse_mode='HTML'
                        )
                    else:
                        await query.edit_message_text(
                            text,
                            reply_markup=get_main_menu_keyboard(is_admin),
                            parse_mode='HTML'
                        )
                except:
                    await query.answer("❌ Не загрузилось", show_alert=True)
        else:
            # Если баннер не найден, отправляем только текст
            try:
                if query.message.photo:
                    # Если сообщение с фото, удаляем его и отправляем новое текстовое
                    try:
                        await query.delete_message()
                        await query.message.reply_text(
                            text,
                            reply_markup=get_main_menu_keyboard(is_admin),
                            parse_mode='HTML'
                        )
                    except Exception as e:
                        logger.error(f"не сменилось: {e}")
                        # Если не получилось удалить, пробуем изменить caption
                        try:
                            await query.edit_message_caption(
                                caption=text,
                                reply_markup=get_main_menu_keyboard(is_admin),
                                parse_mode='HTML'
                            )
                        except:
                            # Если и это не получилось, отправляем новое сообщение
                            await query.message.reply_text(
                                text,
                                reply_markup=get_main_menu_keyboard(is_admin),
                                parse_mode='HTML'
                            )
                else:
                    await query.edit_message_text(
                        text,
                        reply_markup=get_main_menu_keyboard(is_admin),
                        parse_mode='HTML'
                    )
            except Exception as e:
                logger.error(f"не показалось: {e}")
                await query.answer("❌ Не загрузилось", show_alert=True)

    elif data == "menu_profile":
        await show_profile(query, user.id)

    elif data == "menu_stats":
        await show_statistics(query, user.id)

    elif data == "menu_top":
        await show_top(query, page=0)

    elif data.startswith("top_page_"):
        # Пагинация больше не используется, просто показываем топ
        await show_top(query, page=0)

    elif data == "menu_history":
        await show_history(query, context, user.id, page=0, return_to="menu_main")

    elif data.startswith("history_page_"):
        # Формат: history_page_USERID_PAGE или history_page_USERID_PAGE_RETURNTO
        parts = data.split("_")
        if len(parts) >= 4:
            target_user_id = int(parts[2])
            page = int(parts[3])
            return_to = "_".join(parts[4:]) if len(parts) > 4 else "menu_main"
            await show_history(query, context, target_user_id, page, return_to)
        else:
            await show_history(query, context, user.id, page=0)

    elif data.startswith("history_detail_"):
        # Формат: history_detail_REPID_USERID_PAGE_RETURNTO или history_detail_REPID_USERID_PAGE
        parts = data.split("_")
        if len(parts) >= 5:
            rep_id = int(parts[2])
            target_user_id = int(parts[3])
            page = int(parts[4])
            # Обрабатываем return_to правильно
            if len(parts) > 5:
                if parts[5] == "found" and len(parts) > 6:
                    return_to = f"found_user_{parts[6]}"
                elif parts[5] == "admin":
                    return_to = "admin_users"
                else:
                    return_to = "_".join(parts[5:])
            else:
                return_to = "menu_main"
            await show_history_detail(query, context, rep_id, target_user_id, page, return_to)
        else:
            await query.answer("❌ Кривой запрос", show_alert=True)
    
    elif data.startswith("share_rep_"):
        rep_id = int(data.split("_")[-1])
        rep = await db.get_reputation_by_id(rep_id)
        if not rep:
            await query.answer("❌ Запись не найдена", show_alert=True)
            return
        
        photo_file_id = rep.get('photo_file_id')
        media_type = rep.get('media_type', 'photo')
        comment = rep.get('comment', '')
        from_name = rep.get('from_username') or rep.get('from_first_name') or 'Неизвестно'
        to_name = rep.get('to_username') or rep.get('to_first_name') or 'Неизвестно'
        value = rep.get('value', 0)
        rep_type = "+реп" if value > 0 else "-реп"
        
        share_text = f"{rep_type} от {from_name} для {to_name}"
        if comment:
            share_text += f"\n💬 {comment}"
        
        try:
            if photo_file_id:
                if media_type == "video":
                    await context.bot.send_video(
                        chat_id=query.from_user.id,
                        video=photo_file_id,
                        caption=share_text,
                        parse_mode='HTML'
                    )
                else:
                    try:
                        await context.bot.send_photo(
                            chat_id=query.from_user.id,
                            photo=photo_file_id,
                            caption=share_text,
                            parse_mode='HTML'
                        )
                    except Exception as photo_error:
                        # Если не удалось отправить как фото, пробуем как видео
                        if "video" in str(photo_error).lower():
                            await context.bot.send_video(
                                chat_id=query.from_user.id,
                                video=photo_file_id,
                                caption=share_text,
                                parse_mode='HTML'
                            )
                        else:
                            raise photo_error
            else:
                await context.bot.send_message(
                    chat_id=query.from_user.id,
                    text=share_text,
                    parse_mode='HTML'
                )
            await query.answer("✅ Отправлено в ЛС", show_alert=True)
        except Exception as e:
            logger.error(f"не отправилось: {e}")
            await query.answer("❌ Не отправилось", show_alert=True)

    elif data == "history_info":
        # Просто показываем информацию о текущей странице (ничего не делаем)
        await query.answer()

    elif data == "menu_send_rep":
        text = (
            "📤 <b>Отправить репутацию</b>\n\n"
            "В группе с ботом:\n"
            "• Ответь на сообщение: <code>+реп, коммент</code> или <code>-реп, коммент</code>\n"
            "• Или: <code>+реп @username коммент</code> + фото/видео\n"
            "Скриншот обязателен."
        )
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Назад", callback_data="menu_main")]
        ])
        try:
            if query.message.photo:
                await query.delete_message()
                await query.message.reply_text(
                    text,
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
            else:
                await query.edit_message_text(
                    text,
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
        except Exception as e:
            logger.error(f"не показалось: {e}")
            await query.answer("❌ Не загрузилось", show_alert=True)

    elif data == "menu_search":
        import os
        text = (
            "🔍 <b>Поиск</b>\n\n"
            "ID или @username. Юзер должен быть знаком боту."
        )
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Назад", callback_data="menu_main")]
        ])
        banner_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "images", "ПОИСКПОЛЬЗОВАТЕЛЯ.png")
        
        try:
            if query.message.photo:
                try:
                    await query.delete_message()
                    if os.path.exists(banner_path):
                        with open(banner_path, 'rb') as photo:
                            await query.message.reply_photo(
                                photo=photo,
                                caption=text,
                                reply_markup=keyboard,
                                parse_mode='HTML'
                            )
                    else:
                        await query.message.reply_text(
                            text,
                            reply_markup=keyboard,
                            parse_mode='HTML'
                        )
                except Exception as e:
                    logger.error(f"не сменилось: {e}")
                    if os.path.exists(banner_path):
                        try:
                            from telegram import InputMediaPhoto
                            with open(banner_path, 'rb') as photo:
                                await query.edit_message_media(
                                    media=InputMediaPhoto(
                                        media=photo,
                                        caption=text,
                                        parse_mode='HTML'
                                    ),
                                    reply_markup=keyboard
                                )
                        except:
                            await query.edit_message_caption(
                                caption=text,
                                reply_markup=keyboard,
                                parse_mode='HTML'
                            )
                    else:
                        await query.edit_message_caption(
                            caption=text,
                            reply_markup=keyboard,
                            parse_mode='HTML'
                        )
            else:
                if os.path.exists(banner_path):
                    try:
                        await query.delete_message()
                        with open(banner_path, 'rb') as photo:
                            await query.message.reply_photo(
                                photo=photo,
                                caption=text,
                                reply_markup=keyboard,
                                parse_mode='HTML'
                            )
                    except Exception as e:
                        logger.error(f"не отправился баннер: {e}")
                        await query.edit_message_text(
                            text,
                            reply_markup=keyboard,
                            parse_mode='HTML'
                        )
                else:
                    await query.edit_message_text(
                        text,
                        reply_markup=keyboard,
                        parse_mode='HTML'
                    )
        except Exception as e:
            logger.error(f"не показалось: {e}")
            await query.answer("❌ Не загрузилось", show_alert=True)
        
        context.user_data['waiting_for_search'] = True

    elif data == "menu_close":
        await query.delete_message()

    elif data.startswith("user_profile_"):
        target_id = int(data.split("_")[-1])
        await show_user_profile(query, target_id)

    elif data.startswith("user_stats_"):
        target_id = int(data.split("_")[-1])
        await show_user_statistics(query, target_id)

    elif data.startswith("user_history_"):
        target_id = int(data.split("_")[-1])
        await show_history(query, context, target_id, page=0, return_to="found_user")
    
    elif data.startswith("found_user_"):
        target_id = int(data.split("_")[-1])
        await show_found_user(query, target_id)


async def show_profile(query, user_id: int):
    import os
    profile = await db.get_user_profile(user_id)
    if not profile:
        try:
            if query.message.photo:
                await query.delete_message()
                await query.message.reply_text("❌ Нет в базе.")
            else:
                await query.edit_message_text("❌ Нет в базе.")
        except:
            await query.message.reply_text("❌ Нет в базе.")
        return

    username = profile.get('username') or 'Не указан'
    first_name = profile.get('first_name') or 'Не указано'
    reputation = profile.get('reputation', 0)
    plus_reps = profile.get('plus_reps', 0)
    minus_reps = profile.get('minus_reps', 0)
    created_at = profile.get('created_at', 'Неизвестно')
    
    # Форматирование даты
    date_str = created_at[:10] if len(str(created_at)) > 10 else str(created_at)
    status_emoji = "✅" if reputation >= 0 else "❌"
    total_reps = plus_reps + minus_reps

    # Вычисляем проценты
    if total_reps > 0:
        plus_percent = (plus_reps / total_reps) * 100
        minus_percent = (minus_reps / total_reps) * 100
    else:
        plus_percent = 0.0
        minus_percent = 0.0
    
    text = (
        f"🧍 <b>Профиль пользователя</b>\n\n"
    )
    
    # Сначала статистика
    text += f"<blockquote>🏆 {total_reps} шт. · {plus_percent:.1f}% положительных ·\n{minus_percent:.1f}% отрицательных</blockquote>\n\n"
    
    # Затем имя
    if username != 'Не указан':
        text += f"👤 Имя: <a href='tg://user?id={user_id}'><b>{first_name}</b></a>\n"
    else:
        text += f"👤 Имя: <b>{first_name}</b>\n"
    
    text += f"📅 Регистрация: {date_str}"

    # Путь к баннеру
    banner_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "images", "ПРОФИЛЬ.png")
    
    try:
        if query.message.photo:
            # Если сообщение с фото, удаляем его и отправляем новое
            try:
                await query.delete_message()
                if os.path.exists(banner_path):
                    with open(banner_path, 'rb') as photo:
                        await query.message.reply_photo(
                            photo=photo,
                            caption=text,
                            reply_markup=get_profile_keyboard(),
                            parse_mode='HTML'
                        )
                else:
                    await query.message.reply_text(
                        text,
                        reply_markup=get_profile_keyboard(),
                        parse_mode='HTML'
                    )
            except Exception as e:
                logger.error(f"не сменилось: {e}")
                # Если не получилось удалить, пробуем изменить медиа
                if os.path.exists(banner_path):
                    try:
                        from telegram import InputMediaPhoto
                        with open(banner_path, 'rb') as photo:
                            await query.edit_message_media(
                                media=InputMediaPhoto(
                                    media=photo,
                                    caption=text,
                                    parse_mode='HTML'
                                ),
                                reply_markup=get_profile_keyboard()
                            )
                    except:
                        await query.edit_message_caption(
                            caption=text,
                            reply_markup=get_profile_keyboard(),
                            parse_mode='HTML'
                        )
                else:
                    await query.edit_message_caption(
                        caption=text,
                        reply_markup=get_profile_keyboard(),
                        parse_mode='HTML'
                    )
        else:
            # Если сообщение без фото, проверяем наличие баннера
            if os.path.exists(banner_path):
                try:
                    await query.delete_message()
                    with open(banner_path, 'rb') as photo:
                        await query.message.reply_photo(
                            photo=photo,
                            caption=text,
                            reply_markup=get_profile_keyboard(),
                            parse_mode='HTML'
                        )
                except Exception as e:
                    logger.error(f"не отправился баннер: {e}")
                    await query.edit_message_text(
                        text,
                        reply_markup=get_profile_keyboard(),
                        parse_mode='HTML'
                    )
            else:
                await query.edit_message_text(
                    text,
                    reply_markup=get_profile_keyboard(),
                    parse_mode='HTML'
                )
    except Exception as e:
        logger.error(f"не показалось: {e}")
        await query.answer("❌ Не загрузилось", show_alert=True)


async def show_statistics(query, user_id: int):
    import os
    stats = await db.get_user_statistics(user_id)
    profile = await db.get_user_profile(user_id)

    received = stats.get('received', {})
    given = stats.get('given', {})

    # Обработка среднего значения (может быть None)
    avg_rep = received.get('avg_reputation') or 0
    if avg_rep is None:
        avg_rep = 0

    total_received = received.get('total_received', 0) or 0
    total_given = given.get('total_given', 0) or 0
    current_rep = profile.get('reputation', 0) if profile else 0
    
    plus_received = received.get('plus_received', 0) or 0
    minus_received = received.get('minus_received', 0) or 0
    plus_given = given.get('plus_given', 0) or 0
    minus_given = given.get('minus_given', 0) or 0
    
    text = (
        f"📊 <b>Статистика</b>\n\n"
        f"<blockquote>"
        f"📥 Получено: Всего — {total_received} Шт. +Реп {plus_received}/−Реп {minus_received}\n"
        f"📤 Поставлено: Всего — {total_given} Шт. +Реп {plus_given}/−Реп {minus_given}"
        f"</blockquote>"
    )

    # Путь к баннеру статистики
    banner_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "images", "Статистика.png")

    try:
        if query.message.photo:
            try:
                await query.delete_message()
                if os.path.exists(banner_path):
                    with open(banner_path, 'rb') as photo:
                        await query.message.reply_photo(
                            photo=photo,
                            caption=text,
                            reply_markup=get_stats_keyboard(),
                            parse_mode='HTML'
                        )
                else:
                    await query.message.reply_text(
                        text,
                        reply_markup=get_stats_keyboard(),
                        parse_mode='HTML'
                    )
            except Exception as e:
                logger.error(f"не сменилось: {e}")
                if os.path.exists(banner_path):
                    try:
                        from telegram import InputMediaPhoto
                        with open(banner_path, 'rb') as photo:
                            await query.edit_message_media(
                                media=InputMediaPhoto(
                                    media=photo,
                                    caption=text,
                                    parse_mode='HTML'
                                ),
                                reply_markup=get_stats_keyboard()
                            )
                    except:
                        await query.edit_message_caption(
                            caption=text,
                            reply_markup=get_stats_keyboard(),
                            parse_mode='HTML'
                        )
                else:
                    await query.edit_message_caption(
                        caption=text,
                        reply_markup=get_stats_keyboard(),
                        parse_mode='HTML'
                    )
        else:
            if os.path.exists(banner_path):
                try:
                    await query.delete_message()
                    with open(banner_path, 'rb') as photo:
                        await query.message.reply_photo(
                            photo=photo,
                            caption=text,
                            reply_markup=get_stats_keyboard(),
                            parse_mode='HTML'
                        )
                except Exception as e:
                    logger.error(f"не отправился баннер: {e}")
                    await query.edit_message_text(
                        text,
                        reply_markup=get_stats_keyboard(),
                        parse_mode='HTML'
                    )
            else:
                await query.edit_message_text(
                    text,
                    reply_markup=get_stats_keyboard(),
                    parse_mode='HTML'
                )
    except Exception as e:
        logger.error(f"не показалось: {e}")
        await query.answer("❌ Не загрузилось", show_alert=True)


async def show_top(query, page: int = 0):
    import os
    limit = 15
    offset = 0  # Всегда показываем первые 15
    top_users = await db.get_top_users(limit, offset)

    # Путь к баннеру
    banner_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "images", "ТОПУЧАСТНИКОВ.png")
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅️ Главное меню", callback_data="menu_main")]
    ])

    if not top_users:
        text = "🏆 <b>Топ участников</b>\n\nПока никого нет в топе."
        try:
            if query.message.photo:
                try:
                    await query.delete_message()
                    if os.path.exists(banner_path):
                        with open(banner_path, 'rb') as photo:
                            await query.message.reply_photo(
                                photo=photo,
                                caption=text,
                                reply_markup=keyboard,
                                parse_mode='HTML'
                            )
                    else:
                        await query.message.reply_text(
                            text,
                            reply_markup=keyboard,
                            parse_mode='HTML'
                        )
                except:
                    await query.edit_message_caption(
                        caption=text,
                        reply_markup=keyboard,
                        parse_mode='HTML'
                    )
            else:
                if os.path.exists(banner_path):
                    try:
                        await query.delete_message()
                        with open(banner_path, 'rb') as photo:
                            await query.message.reply_photo(
                                photo=photo,
                                caption=text,
                                reply_markup=keyboard,
                                parse_mode='HTML'
                            )
                    except:
                        await query.edit_message_text(
                            text,
                            reply_markup=keyboard,
                            parse_mode='HTML'
                        )
                else:
                    await query.edit_message_text(
                        text,
                        reply_markup=keyboard,
                        parse_mode='HTML'
                    )
        except Exception as e:
            logger.error(f"не показалось: {e}")
        return

    # Эмодзи для топ-3
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    
    text = f"🏆 <b>Топ участников</b>\n\n"
    for i, user in enumerate(top_users, start=1):
        # Приоритет: username, если нет - first_name, если нет - "Пользователь"
        username = user.get('username')
        if username:
            name = f"@{username}"
        else:
            name = user.get('first_name') or 'Пользователь'
        rep = user.get('reputation', 0)
        medal = medals.get(i, "•")
        text += f"{medal} <b>{i}.</b> {name} - ⭐ <b>{rep}</b>\n"

    try:
        if query.message.photo:
            try:
                await query.delete_message()
                if os.path.exists(banner_path):
                    with open(banner_path, 'rb') as photo:
                        await query.message.reply_photo(
                            photo=photo,
                            caption=text,
                            reply_markup=keyboard,
                            parse_mode='HTML'
                        )
                else:
                    await query.message.reply_text(
                        text,
                        reply_markup=keyboard,
                        parse_mode='HTML'
                    )
            except Exception as e:
                logger.error(f"не сменилось: {e}")
                if os.path.exists(banner_path):
                    try:
                        from telegram import InputMediaPhoto
                        with open(banner_path, 'rb') as photo:
                            await query.edit_message_media(
                                media=InputMediaPhoto(
                                    media=photo,
                                    caption=text,
                                    parse_mode='HTML'
                                ),
                                reply_markup=keyboard
                            )
                    except:
                        await query.edit_message_caption(
                            caption=text,
                            reply_markup=keyboard,
                            parse_mode='HTML'
                        )
                else:
                    await query.edit_message_caption(
                        caption=text,
                        reply_markup=keyboard,
                        parse_mode='HTML'
                    )
        else:
            if os.path.exists(banner_path):
                try:
                    await query.delete_message()
                    with open(banner_path, 'rb') as photo:
                        await query.message.reply_photo(
                            photo=photo,
                            caption=text,
                            reply_markup=keyboard,
                            parse_mode='HTML'
                        )
                except Exception as e:
                    logger.error(f"не отправился баннер: {e}")
                    await query.edit_message_text(
                        text,
                        reply_markup=keyboard,
                        parse_mode='HTML'
                    )
            else:
                await query.edit_message_text(
                    text,
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
    except Exception as e:
        logger.error(f"не показалось: {e}")
        await query.answer("❌ Не загрузилось", show_alert=True)


async def show_history(query, context, user_id: int, page: int = 0, return_to: str = "menu_main"):
    import os
    
    items_per_page = 10
    total_count = await db.get_reputation_history_count(user_id)
    total_pages = max(1, (total_count + items_per_page - 1) // items_per_page)
    
    if page >= total_pages:
        page = total_pages - 1
    if page < 0:
        page = 0
    
    history = await db.get_reputation_history(user_id, limit=items_per_page, offset=page * items_per_page)

    banner_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "images", "ИСТОРИЯ.png")
    
    chat_id = query.message.chat_id
    
    if not history:
        text = "📜 <b>Вся репутация пользователя.</b>\n\n<blockquote>Отзывов пока нет.</blockquote>"
        # Формируем клавиатуру с учетом контекста возврата
        buttons = []
        if return_to == "found_user":
            buttons.append([InlineKeyboardButton("⬅️ Назад", callback_data=f"found_user_{user_id}")])
        elif return_to == "admin_users":
            buttons.append([InlineKeyboardButton("⬅️ Назад", callback_data="admin_users")])
        else:
            buttons.append([InlineKeyboardButton("⬅️ Главное меню", callback_data="menu_main")])
        keyboard = InlineKeyboardMarkup(buttons)
        
        try:
            need_delete = query.message.photo or query.message.video
            if need_delete:
                await query.delete_message()
            
            if os.path.exists(banner_path):
                with open(banner_path, 'rb') as photo:
                    await context.bot.send_photo(
                        chat_id=chat_id,
                        photo=photo,
                        caption=text,
                        reply_markup=keyboard,
                        parse_mode='HTML'
                    )
            else:
                if need_delete:
                    await context.bot.send_message(
                        chat_id=chat_id,
                        text=text,
                        reply_markup=keyboard,
                        parse_mode='HTML'
                    )
                else:
                    await query.edit_message_text(
                        text,
                        reply_markup=keyboard,
                        parse_mode='HTML'
                    )
        except Exception as e:
            logger.error(f"не показалось: {e}")
        return

    # Формируем список записей с кнопками для детального просмотра
    text = f"📜 <b>Вся репутация пользователя</b>\n\n"
    text += f"<blockquote>📊 Всего записей: {total_count} | Страница {page+1}/{total_pages}</blockquote>\n\n"
    
    buttons = []
    history_lines = []
    
    for idx, item in enumerate(history, start=1):
        from_name = item.get('from_username') or item.get('from_first_name') or 'Неизвестно'
        value = item.get('value', 0)
        rep_type = "+REP" if value > 0 else "-REP"
        created = item.get('created_at', '')
        rep_id = item.get('id')
        
        # Форматирование даты
        if created:
            try:
                from datetime import datetime
                dt = datetime.fromisoformat(created.replace('Z', '+00:00'))
                date_str = dt.strftime('%d.%m.%Y')
            except:
                date_str = created[:10] if len(created) > 10 else created[:8]
        else:
            date_str = 'Неизвестно'
        
        # Формируем строку записи
        history_lines.append(f"{from_name} {rep_type} {date_str}")
        
        # Добавляем кнопку для детального просмотра
        if rep_id:
            # Передаем информацию о возврате в callback_data
            if return_to == "found_user":
                return_info = f"found_user_{user_id}"
            elif return_to == "admin_users":
                return_info = "admin_users"
            else:
                return_info = "menu_main"
            buttons.append([InlineKeyboardButton(
                f"📄 {from_name} {rep_type} {date_str}",
                callback_data=f"history_detail_{rep_id}_{user_id}_{page}_{return_info}"
            )])
    
    # Добавляем историю в цитату
    text += "<blockquote>" + "\n".join(history_lines) + "</blockquote>"
    
    # Добавляем кнопки пагинации
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton("◀️", callback_data=f"history_page_{user_id}_{page-1}_{return_to}"))
    
    nav_buttons.append(InlineKeyboardButton(f"[{page+1}/{total_pages}]", callback_data="history_info"))
    
    if page < total_pages - 1:
        nav_buttons.append(InlineKeyboardButton("▶️", callback_data=f"history_page_{user_id}_{page+1}_{return_to}"))
    
    if nav_buttons:
        buttons.append(nav_buttons)
    
    # Кнопка возврата зависит от контекста
    if return_to == "found_user":
        buttons.append([InlineKeyboardButton("⬅️ Назад", callback_data=f"found_user_{user_id}")])
    elif return_to == "admin_users":
        buttons.append([InlineKeyboardButton("⬅️ Назад", callback_data="admin_users")])
    else:
        buttons.append([InlineKeyboardButton("⬅️ Главное меню", callback_data="menu_main")])
    
    keyboard = InlineKeyboardMarkup(buttons)
    
    # Отправляем сообщение
    try:
        need_delete = query.message.photo or query.message.video
        if need_delete:
            await query.delete_message()
        
        if os.path.exists(banner_path):
            with open(banner_path, 'rb') as photo:
                await context.bot.send_photo(
                    chat_id=chat_id,
                    photo=photo,
                    caption=text,
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
        else:
            if need_delete:
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=text,
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
            else:
                await query.edit_message_text(
                    text,
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
    except Exception as e:
        logger.error(f"не показалось: {e}")


async def show_history_detail(query, context, rep_id: int, user_id: int, page: int = 0, return_to: str = "menu_main"):
    rep = await db.get_reputation_by_id(rep_id)
    
    if not rep:
        await query.answer("❌ Запись не найдена", show_alert=True)
        await show_history(query, context, user_id, page, return_to)
        return
    
    from_name = rep.get('from_username') or rep.get('from_first_name') or 'Неизвестно'
    to_name = rep.get('to_username') or rep.get('to_first_name') or 'Неизвестно'
    value = rep.get('value', 0)
    comment = rep.get('comment')
    photo_file_id = rep.get('photo_file_id')
    media_type = rep.get('media_type', 'photo')
    created = rep.get('created_at', '')
    
    if created:
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(created.replace('Z', '+00:00'))
            months = {
                1: 'января', 2: 'февраля', 3: 'марта', 4: 'апреля',
                5: 'мая', 6: 'июня', 7: 'июля', 8: 'августа',
                9: 'сентября', 10: 'октября', 11: 'ноября', 12: 'декабря'
            }
            month_name = months.get(dt.month, '')
            date_str = f"{dt.day} {month_name} {dt.year} года"
            time_str = dt.strftime('%H:%M')
        except:
            date_str = created[:10] if len(created) > 10 else created[:8]
            time_str = ''
    else:
        date_str = 'Неизвестно'
        time_str = ''
    
    # Получаем ID пользователей
    from_user_id = rep.get('from_user_id')
    to_user_id = rep.get('to_user_id')
    
    # Формируем текст с кликабельными именами
    text = f"<b>Отправитель:</b> <a href='tg://user?id={from_user_id}'>{from_name}</a>\n"
    text += f"<b>Получатель:</b> <a href='tg://user?id={to_user_id}'>{to_name}</a>\n"
    text += f"<b>Дата отправки:</b> {date_str}"
    if time_str:
        text += f" {time_str}"
    
    if comment:
        text += f"\n\n💬 <b>Комментарий:</b>\n{comment}"
    
    # Отправляем сообщение
    try:
        # Проверяем, что photo_file_id не пустой и не None
        if photo_file_id and str(photo_file_id).strip():
            if media_type == "video":
                from telegram import InputMediaVideo
                try:
                    await query.edit_message_media(
                        media=InputMediaVideo(
                            media=photo_file_id,
                            caption=text,
                            parse_mode='HTML'
                        ),
                        reply_markup=get_history_detail_keyboard(rep_id, user_id, page, return_to)
                    )
                except Exception as video_error:
                    logger.error(f"не отправилось видео: {video_error}")
                    # Если видео недоступно, отправляем текст
                    raise video_error
            else:
                try:
                    await query.edit_message_media(
                        media=InputMediaPhoto(
                            media=photo_file_id,
                            caption=text,
                            parse_mode='HTML'
                        ),
                        reply_markup=get_history_detail_keyboard(rep_id, user_id, page, return_to)
                    )
                except Exception as photo_error:
                    error_str = str(photo_error).lower()
                    # Если не удалось отправить как фото, пробуем как видео (для старых записей)
                    if "video" in error_str:
                        from telegram import InputMediaVideo
                        await query.edit_message_media(
                            media=InputMediaVideo(
                                media=photo_file_id,
                                caption=text,
                                parse_mode='HTML'
                            ),
                            reply_markup=get_history_detail_keyboard(rep_id, user_id, page, return_to)
                        )
                    elif "media_empty" in error_str or "empty" in error_str:
                        # Медиа недоступно, отправляем текст
                        logger.warning(f"медиа недоступно {rep_id}")
                        raise photo_error
                    else:
                        raise photo_error
        else:
            # Нет медиа, отправляем текст
            # Сначала пробуем удалить сообщение с фото и отправить новое
            try:
                chat_id = query.message.chat_id
                await query.delete_message()
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=text,
                    reply_markup=get_history_detail_keyboard(rep_id, user_id, page, return_to),
                    parse_mode='HTML'
                )
            except Exception as del_error:
                logger.error(f"не отправилось: {del_error}")
                try:
                    await query.edit_message_caption(
                        caption=text,
                        reply_markup=get_history_detail_keyboard(rep_id, user_id, page, return_to),
                        parse_mode='HTML'
                    )
                except:
                    await query.edit_message_text(
                        text,
                        reply_markup=get_history_detail_keyboard(rep_id, user_id, page, return_to),
                        parse_mode='HTML'
                    )
    except Exception as e:
        logger.error(f"не показалось: {e}")
        # Попробуем отправить как текст если не удалось отправить медиа
        try:
            chat_id = query.message.chat_id
            await query.delete_message()
            await context.bot.send_message(
                chat_id=chat_id,
                text=text,
                reply_markup=get_history_detail_keyboard(rep_id, user_id, page, return_to),
                parse_mode='HTML'
            )
        except Exception as e2:
            logger.error(f"не отправилось: {e2}")
            try:
                await query.edit_message_caption(
                    caption=text,
                    reply_markup=get_history_detail_keyboard(rep_id, user_id, page, return_to),
                    parse_mode='HTML'
                )
            except:
                try:
                    await query.edit_message_text(
                        text,
                        reply_markup=get_history_detail_keyboard(rep_id, user_id, page, return_to),
                        parse_mode='HTML'
                    )
                except:
                    await query.answer("❌ Не загрузилось", show_alert=True)


async def show_settings(query, user_id: int):
    import os
    settings = await db.get_user_settings(user_id)

    notifications_enabled = "✅" if settings.get('notifications_enabled') else "❌"
    notification_type = settings.get('notification_type', 'both')
    
    type_translations = {
        'both': 'Везде',
        'private': 'Только в ЛС',
        'group': 'Только в группе',
        'silent': 'Тишина'
    }
    notification_type_ru = type_translations.get(notification_type, notification_type)

    text = (
        f"⚙️ <b>Настройки</b>\n\n"
        f"🔔 Уведомления: {notifications_enabled}\n"
        f"📬 Тип уведомлений: <b>{notification_type_ru}</b>"
    )

    try:
        if query.message.photo:
            try:
                await query.delete_message()
                await query.message.reply_text(
                    text,
                    reply_markup=get_settings_keyboard(settings),
                    parse_mode='HTML'
                )
            except Exception as e:
                logger.error(f"не сменилось: {e}")
                await query.edit_message_caption(
                    caption=text,
                    reply_markup=get_settings_keyboard(settings),
                    parse_mode='HTML'
                )
        else:
            await query.edit_message_text(
                text,
                reply_markup=get_settings_keyboard(settings),
                parse_mode='HTML'
            )
    except Exception as e:
        logger.error(f"не показалось: {e}")
        await query.answer("❌ Не загрузилось", show_alert=True)


async def show_user_profile(query, user_id: int):
    profile = await db.get_user_profile(user_id)
    if not profile:
        await query.edit_message_text("❌ Нет в базе.")
        return

    username = profile.get('username') or 'Не указан'
    first_name = profile.get('first_name') or 'Не указано'
    reputation = profile.get('reputation', 0)
    plus_reps = profile.get('plus_reps', 0)
    minus_reps = profile.get('minus_reps', 0)
    created_at = profile.get('created_at', 'Неизвестно')
    
    # Форматирование даты
    date_str = created_at[:10] if len(str(created_at)) > 10 else str(created_at)
    status_emoji = "✅" if reputation >= 0 else "❌"
    total_reps = plus_reps + minus_reps

    # Вычисляем проценты
    if total_reps > 0:
        plus_percent = (plus_reps / total_reps) * 100
        minus_percent = (minus_reps / total_reps) * 100
    else:
        plus_percent = 0.0
        minus_percent = 0.0

    text = (
        f"🧍 <b>Профиль пользователя</b>\n\n"
    )
    
    # Сначала статистика
    text += f"<blockquote>🏆 {total_reps} шт. · {plus_percent:.1f}% положительных ·\n{minus_percent:.1f}% отрицательных</blockquote>\n\n"
    
    # Затем имя
    if username != 'Не указан':
        text += f"👤 Имя: <a href='tg://user?id={user_id}'><b>{first_name}</b></a>\n"
    else:
        text += f"👤 Имя: <b>{first_name}</b>\n"
    
    text += f"📅 Регистрация: {date_str}"

    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton("📊 Статистика", callback_data=f"user_stats_{user_id}"),
                InlineKeyboardButton("📜 История", callback_data=f"user_history_{user_id}")
            ],
            [InlineKeyboardButton("⬅️ Назад", callback_data=f"found_user_{user_id}")]
        ]),
        parse_mode='HTML'
    )


async def toggle_notifications(query, user_id: int):
    settings = await db.get_user_settings(user_id)
    current_status = settings.get('notifications_enabled', 1)
    new_status = 0 if current_status else 1
    
    await db.update_user_settings(user_id, notifications_enabled=new_status)
    await show_settings(query, user_id)


async def change_notification_type(query, user_id: int, ntype: str):
    valid_types = ['both', 'private', 'group', 'silent']
    if ntype not in valid_types:
        await query.answer("❌ Кривой тип")
        return
    
    await db.update_user_settings(user_id, notification_type=ntype)
    await show_settings(query, user_id)


async def show_user_statistics(query, user_id: int):
    import os
    stats = await db.get_user_statistics(user_id)
    profile = await db.get_user_profile(user_id)

    received = stats.get('received', {})
    given = stats.get('given', {})

    avg_rep = received.get('avg_reputation') or 0
    if avg_rep is None:
        avg_rep = 0

    total_received = received.get('total_received', 0) or 0
    total_given = given.get('total_given', 0) or 0
    current_rep = profile.get('reputation', 0) if profile else 0
    
    plus_received = received.get('plus_received', 0) or 0
    minus_received = received.get('minus_received', 0) or 0
    plus_given = given.get('plus_given', 0) or 0
    minus_given = given.get('minus_given', 0) or 0
    
    text = (
        f"📊 <b>Статистика пользователя</b>\n\n"
        f"📥 <b>Получено:</b> Всего - <b>{total_received}</b> Шт. +Реп {plus_received}/-реп {minus_received}\n"
        f"📤 <b>Поставлено:</b> Всего - <b>{total_given}</b> Шт. +Реп {plus_given}/-реп {minus_given}"
    )

    # Путь к баннеру статистики
    banner_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "images", "Статистика.png")
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📄 Профиль", callback_data=f"user_profile_{user_id}"),
            InlineKeyboardButton("📜 История", callback_data=f"user_history_{user_id}")
        ],
        [InlineKeyboardButton("⬅️ Назад", callback_data=f"found_user_{user_id}")]
    ])

    try:
        if query.message.photo:
            try:
                await query.delete_message()
                if os.path.exists(banner_path):
                    with open(banner_path, 'rb') as photo:
                        await query.message.reply_photo(
                            photo=photo,
                            caption=text,
                            reply_markup=keyboard,
                            parse_mode='HTML'
                        )
                else:
                    await query.message.reply_text(
                        text,
                        reply_markup=keyboard,
                        parse_mode='HTML'
                    )
            except Exception as e:
                logger.error(f"Ошибка при удалении фото и отправке статистики пользователя: {e}")
                if os.path.exists(banner_path):
                    try:
                        from telegram import InputMediaPhoto
                        with open(banner_path, 'rb') as photo:
                            await query.edit_message_media(
                                media=InputMediaPhoto(
                                    media=photo,
                                    caption=text,
                                    parse_mode='HTML'
                                ),
                                reply_markup=keyboard
                            )
                    except:
                        await query.edit_message_caption(
                            caption=text,
                            reply_markup=keyboard,
                            parse_mode='HTML'
                        )
                else:
                    await query.edit_message_caption(
                        caption=text,
                        reply_markup=keyboard,
                        parse_mode='HTML'
                    )
        else:
            if os.path.exists(banner_path):
                try:
                    await query.delete_message()
                    with open(banner_path, 'rb') as photo:
                        await query.message.reply_photo(
                            photo=photo,
                            caption=text,
                            reply_markup=keyboard,
                            parse_mode='HTML'
                        )
                except Exception as e:
                    logger.error(f"не отправился баннер: {e}")
                    await query.edit_message_text(
                        text,
                        reply_markup=keyboard,
                        parse_mode='HTML'
                    )
            else:
                await query.edit_message_text(
                    text,
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
    except Exception as e:
        logger.error(f"не показалось: {e}")
        await query.answer("❌ Не загрузилось", show_alert=True)


async def handle_search_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return
    
    waiting_for_search = context.user_data.get('waiting_for_search', False)
    admin_waiting_for_broadcast = context.user_data.get('admin_waiting_for_broadcast', False)
    admin_waiting_for_search = context.user_data.get('admin_waiting_for_search', False)
    admin_waiting_for_logs_user = context.user_data.get('admin_waiting_for_logs_user', False)
    admin_waiting_for_logs_group = context.user_data.get('admin_waiting_for_logs_group', False)
    
    if admin_waiting_for_broadcast or admin_waiting_for_search or admin_waiting_for_logs_user or admin_waiting_for_logs_group:
        return
    
    if not waiting_for_search:
        return

    text = update.message.text.strip()
    if not text:
        await update.message.reply_text(
            "❌ Пожалуйста, отправьте @username или ID пользователя.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data="menu_main")]
            ])
        )
        return

    user_id = None
    profile = None
    

    # Сначала проверяем entities для упоминаний
    username_from_entity = None
    user_id_from_entity = None
    if update.message.entities:
        full_text = update.message.text or update.message.caption or ''
        logger.debug(f"entities: {len(update.message.entities)}")
        for entity in update.message.entities:
            if entity.type == "mention":
                # Извлекаем username из текста (без @)
                if entity.offset < len(full_text) and entity.offset + entity.length <= len(full_text):
                    username_from_entity = full_text[entity.offset+1:entity.offset+entity.length].lower()
                    break
            elif entity.type == "text_mention" and entity.user:
                # Если есть text_mention, используем его напрямую
                target_user = entity.user
                await db.get_or_create_user(
                    target_user.id,
                    target_user.username,
                    target_user.first_name,
                    target_user.last_name
                )
                profile = await db.get_user_profile(target_user.id)
                if profile:
                    user_id = target_user.id
                    user_id_from_entity = target_user.id
                    logger.info(f"Пользователь найден через text_mention: user_id={user_id}")
                    break

    # Если не нашли через entities, пробуем через текст
    if not profile and not user_id_from_entity:
        # Попытка найти по ID
        try:
            user_id = int(text)
            profile = await db.get_user_profile(user_id)
        except ValueError:
            # Попытка найти по username
            search_text = text.lstrip('@').lower().strip()
            # Используем username из entity если есть, иначе из текста
            if username_from_entity:
                search_text = username_from_entity
            elif not search_text:
                logger.debug(f"пустой search_text")
                await update.message.reply_text(
                    "❌ Пожалуйста, отправьте @username или ID пользователя.",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("⬅️ Назад", callback_data="menu_main")]
                    ])
                )
                return
            
            profile = await db.find_user_by_username(search_text)
            if profile:
                user_id = profile.get('user_id')
            else:
                # Пробуем создать пользователя автоматически
                try:
                    profile = await db.create_user_by_username(search_text)
                    if profile:
                        user_id = profile.get('user_id')
                    else:
                        await update.message.reply_text(
                            f"❌ @{search_text} нет в базе. ID или @username — юзер должен быть знаком боту.",
                            reply_markup=InlineKeyboardMarkup([
                                [InlineKeyboardButton("⬅️ Назад", callback_data="menu_main")]
                            ])
                        )
                        context.user_data['waiting_for_search'] = False
                        return
                except Exception as e:
                    logger.error(f"не создался @{search_text}: {e}")
                    await update.message.reply_text(
                        f"❌ @{search_text} нет в базе. ID или @username — юзер должен быть знаком боту.",
                        reply_markup=InlineKeyboardMarkup([
                            [InlineKeyboardButton("⬅️ Назад", callback_data="menu_main")]
                        ])
                    )
                    context.user_data['waiting_for_search'] = False
                    return

    # Проверить существование пользователя
    if not profile:
        await update.message.reply_text(
            f"❌ ID {user_id} нет в базе. Юзер должен быть знаком боту.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data="menu_main")]
            ])
        )
        context.user_data['waiting_for_search'] = False
        return

    # Показать мини-профиль
    name = profile.get('first_name') or profile.get('username') or 'Пользователь'
    username = profile.get('username')
    reputation = profile.get('reputation', 0)

    text = (
        f"👤 <b>Найден пользователь</b>\n\n"
    )
    
    if username:
        text += f"👤 Имя: <a href='tg://user?id={user_id}'>{name}</a>\n"
    else:
        text += f"👤 Имя: {name}\n"
    
    text += f"⭐ Репутация: <b>{reputation}</b>"

    await update.message.reply_text(
        text,
        reply_markup=get_search_keyboard(user_id),
        parse_mode='HTML'
    )

    context.user_data['waiting_for_search'] = False
