from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto
from telegram.ext import ContextTypes
from apps.core.models import Database
import logging

db = Database()
logger = logging.getLogger(__name__)


def get_admin_main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("👥 Управление пользователями", callback_data="admin_users")],
        [InlineKeyboardButton("💬 Управление группами", callback_data="admin_groups")],
        [InlineKeyboardButton("📁 Логи", callback_data="admin_logs")],
        [InlineKeyboardButton("📊 Статистика бота", callback_data="admin_bot_stats")],
        [InlineKeyboardButton("📢 Рассылка", callback_data="admin_broadcast")],
        [InlineKeyboardButton("⬅️ Главное меню", callback_data="menu_main")]
    ])


def get_admin_users_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔍 Найти пользователя", callback_data="admin_search_user")],
        [InlineKeyboardButton("📋 Список пользователей", callback_data="admin_user_list")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="admin_main")]
    ])


def get_admin_groups_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 Список групп", callback_data="admin_group_list")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="admin_main")]
    ])


def get_admin_logs_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 Последние логи", callback_data="admin_logs_recent")],
        [InlineKeyboardButton("🔍 Фильтр по пользователю", callback_data="admin_logs_user")],
        [InlineKeyboardButton("🔍 Фильтр по группе", callback_data="admin_logs_group")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="admin_main")]
    ])


async def handle_admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query:
        return

    await query.answer()
    user = query.from_user

    if not await db.is_admin(user.id):
        await query.edit_message_text("❌ У вас нет прав администратора.")
        return

    data = query.data

    if data == "admin_main":
        import os
        text = "🛠 <b>Админ-панель</b>\n\nЧто делаем?"
        banner_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "images", "АДМИН-ПАНЕЛЬ.png")
        
        try:
            if query.message.photo:
                try:
                    await query.delete_message()
                    if os.path.exists(banner_path):
                        with open(banner_path, 'rb') as photo:
                            await query.message.reply_photo(
                                photo=photo,
                                caption=text,
                                reply_markup=get_admin_main_keyboard(),
                                parse_mode='HTML'
                            )
                    else:
                        await query.message.reply_text(
                            text,
                            reply_markup=get_admin_main_keyboard(),
                            parse_mode='HTML'
                        )
                except Exception as e:
                    logger.error(f"не удалось сменить фото: {e}")
                    if os.path.exists(banner_path):
                        try:
                            with open(banner_path, 'rb') as photo:
                                await query.edit_message_media(
                                    media=InputMediaPhoto(
                                        media=photo,
                                        caption=text,
                                        parse_mode='HTML'
                                    ),
                                    reply_markup=get_admin_main_keyboard()
                                )
                        except:
                            await query.edit_message_caption(
                                caption=text,
                                reply_markup=get_admin_main_keyboard(),
                                parse_mode='HTML'
                            )
                    else:
                        await query.edit_message_caption(
                            caption=text,
                            reply_markup=get_admin_main_keyboard(),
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
                                reply_markup=get_admin_main_keyboard(),
                                parse_mode='HTML'
                            )
                    except Exception as e:
                        logger.error(f"не отправился баннер: {e}")
                        await query.edit_message_text(
                            text,
                            reply_markup=get_admin_main_keyboard(),
                            parse_mode='HTML'
                        )
                else:
                    await query.edit_message_text(
                        text,
                        reply_markup=get_admin_main_keyboard(),
                        parse_mode='HTML'
                    )
        except Exception as e:
            logger.error(f"не показалось: {e}")
            await query.answer("❌ Не загрузилось", show_alert=True)

    elif data == "admin_users":
        try:
            if query.message.photo:
                await query.delete_message()
                await query.message.reply_text(
                    "👥 <b>Управление пользователями</b>\n\nДальше:",
                    reply_markup=get_admin_users_keyboard(),
                    parse_mode='HTML'
                )
            else:
                await query.edit_message_text(
                    "👥 <b>Управление пользователями</b>\n\nДальше:",
                    reply_markup=get_admin_users_keyboard(),
                    parse_mode='HTML'
                )
        except Exception as e:
            logger.error(f"не показалось: {e}")

    elif data == "admin_groups":
        try:
            if query.message.photo:
                await query.delete_message()
                await query.message.reply_text(
                    "💬 <b>Управление группами</b>\n\nДальше:",
                    reply_markup=get_admin_groups_keyboard(),
                    parse_mode='HTML'
                )
            else:
                await query.edit_message_text(
                    "💬 <b>Управление группами</b>\n\nДальше:",
                    reply_markup=get_admin_groups_keyboard(),
                    parse_mode='HTML'
                )
        except Exception as e:
            logger.error(f"не показалось: {e}")

    elif data == "admin_logs":
        try:
            if query.message.photo:
                await query.delete_message()
                await query.message.reply_text(
                    "📁 <b>Логи</b>\n\nДальше:",
                    reply_markup=get_admin_logs_keyboard(),
                    parse_mode='HTML'
                )
            else:
                await query.edit_message_text(
                    "📁 <b>Логи</b>\n\nДальше:",
                    reply_markup=get_admin_logs_keyboard(),
                    parse_mode='HTML'
                )
        except Exception as e:
            logger.error(f"не показалось: {e}")

    elif data == "admin_bot_stats":
        await show_bot_statistics(query)

    elif data == "admin_group_list":
        await show_group_list(query)
    
    elif data.startswith("admin_group_info_"):
        group_id = int(data.split("_")[-1])
        await show_group_info(query, group_id)

    elif data == "admin_logs_recent":
        await show_recent_logs(query)

    elif data == "admin_logs_user":
        await query.edit_message_text(
            "🔍 <b>Фильтр логов по пользователю</b>\n\n"
            "@username или ID:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data="admin_logs")]
            ]),
            parse_mode='HTML'
        )
        context.user_data['admin_waiting_for_logs_user'] = True

    elif data == "admin_logs_group":
        await query.edit_message_text(
            "🔍 <b>Фильтр логов по группе</b>\n\n"
            "ID группы:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data="admin_logs")]
            ]),
            parse_mode='HTML'
        )
        context.user_data['admin_waiting_for_logs_group'] = True

    elif data == "admin_search_user":
        await query.edit_message_text(
            "🔍 <b>Поиск пользователя</b>\n\n@username или ID:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data="admin_users")]
            ]),
            parse_mode='HTML'
        )
        context.user_data['admin_waiting_for_search'] = True

    elif data == "admin_broadcast":
        # очищаем рассылку
        context.user_data['broadcast_text'] = None
        context.user_data['broadcast_photo'] = None
        context.user_data['broadcast_video'] = None
        context.user_data['broadcast_button_text'] = None
        context.user_data['broadcast_button_url'] = None
        context.user_data['admin_waiting_for_broadcast'] = False
        
        await show_broadcast_menu(query, context)
    
    elif data == "admin_broadcast_text":
        await query.edit_message_text(
            "📝 <b>Рассылка: Только текст</b>\n\n"
            "Введи текст рассылки:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data="admin_broadcast")]
            ]),
            parse_mode='HTML'
        )
        context.user_data['admin_waiting_for_broadcast'] = True
        context.user_data['broadcast_type'] = 'text'
    
    elif data == "admin_broadcast_photo":
        await query.edit_message_text(
            "📷 <b>Рассылка: Фото</b>\n\n"
            "Фото + подпись (подпись по желанию):",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data="admin_broadcast")]
            ]),
            parse_mode='HTML'
        )
        context.user_data['admin_waiting_for_broadcast'] = True
        context.user_data['broadcast_type'] = 'photo'
    
    elif data == "admin_broadcast_video":
        await query.edit_message_text(
            "🎬 <b>Рассылка: Видео</b>\n\n"
            "Видео + подпись (подпись по желанию):",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data="admin_broadcast")]
            ]),
            parse_mode='HTML'
        )
        context.user_data['admin_waiting_for_broadcast'] = True
        context.user_data['broadcast_type'] = 'video'
    
    elif data == "admin_broadcast_add_button":
        text_msg = (
            "🔘 <b>Добавить кнопку</b>\n\n"
            "Формат: <code>Текст кнопки | URL</code>\n"
            "Например: <code>Подписаться | https://t.me/channel</code>"
        )
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Назад", callback_data="admin_broadcast_preview")]
        ])
        
        chat_id = query.message.chat_id
        
        try:
            if query.message.photo or query.message.video:
                await query.delete_message()
                await context.bot.send_message(chat_id=chat_id, text=text_msg, reply_markup=keyboard, parse_mode='HTML')
            else:
                await query.edit_message_text(text_msg, reply_markup=keyboard, parse_mode='HTML')
        except Exception as e:
            logger.error(f"не показалась форма кнопки: {e}")
            try:
                await context.bot.send_message(chat_id=chat_id, text=text_msg, reply_markup=keyboard, parse_mode='HTML')
            except:
                pass
        
        context.user_data['admin_waiting_for_button'] = True
    
    elif data == "admin_broadcast_remove_button":
        context.user_data['broadcast_button_text'] = None
        context.user_data['broadcast_button_url'] = None
        try:
            await show_broadcast_preview(query, context)
        except Exception as e:
            logger.error(f"не удалилась кнопка: {e}")
            await query.answer("Кнопка удалена", show_alert=True)
    
    elif data == "admin_broadcast_preview":
        await show_broadcast_preview(query, context)
    
    elif data == "admin_broadcast_send":
        await handle_admin_broadcast_send(update, context)

    elif data == "admin_user_list":
        await show_user_list(query)

    elif data.startswith("admin_broadcast_confirm_"):
        await handle_admin_broadcast_confirm(update, context)

    elif data.startswith("admin_user_list_"):
        parts = data.split("_")
        if len(parts) >= 4:
            try:
                page = int(parts[3])
                await show_user_list(query, page)
            except ValueError:
                await query.answer()
        elif data == "admin_user_list_info":
            await query.answer()

    elif data.startswith("admin_user_"):
        # Обработка действий с пользователем
        parts = data.split("_")
        if len(parts) >= 4:
            action = parts[2]
            user_id = int(parts[3])
            if action == "profile":
                await show_admin_user_profile(query, user_id)
            elif action == "ban":
                await ban_user(query, user_id)
            elif action == "unban":
                await unban_user(query, user_id)
            elif action == "stats":
                await show_admin_user_statistics(query, user_id)
            elif action == "history":
                await show_admin_user_history(query, user_id)


async def show_bot_statistics(query):
    """Показать статистику бота"""
    import os
    stats = await db.get_bot_statistics()

    text = (
        f"📊 <b>Статистика бота</b>\n\n"
        f"👥 <b>Пользователи:</b>\n"
        f"   Всего: <b>{stats.get('total_users', 0)}</b>\n"
        f"   Активных: <b>{stats.get('active_users', 0)}</b>\n"
        f"   С положительной реп: <b>{stats.get('users_with_positive_rep', 0)}</b>\n"
        f"   С отрицательной реп: <b>{stats.get('users_with_negative_rep', 0)}</b>\n\n"
        f"⭐ <b>Репутации:</b>\n"
        f"   Всего: <b>{stats.get('total_reputations', 0)}</b>\n"
        f"   ✅ +реп: <b>{stats.get('plus_reps', 0)}</b>\n"
        f"   ❌ -реп: <b>{stats.get('minus_reps', 0)}</b>\n"
        f"   📈 Средняя репутация: <b>{stats.get('avg_reputation', 0)}</b>\n\n"
        f"📅 <b>Активность:</b>\n"
        f"   За сегодня: <b>{stats.get('reps_today', 0)}</b>\n"
        f"   За неделю: <b>{stats.get('reps_week', 0)}</b>\n"
        f"   За месяц: <b>{stats.get('reps_month', 0)}</b>\n\n"
        f"💬 Групп: <b>{stats.get('total_groups', 0)}</b>"
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅️ Назад", callback_data="admin_main")]
    ])

    try:
        if query.message.photo:
            try:
                await query.delete_message()
                await query.message.reply_text(
                    text,
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
            except Exception as e:
                logger.error(f"не удалось сменить фото: {e}")
                await query.edit_message_caption(
                    caption=text,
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


async def show_user_list(query, page: int = 0):
    users = await db.get_all_users(limit=20, offset=page * 20)
    total_count = await db.get_user_count()
    total_pages = max(1, (total_count + 19) // 20)

    if not users:
        await query.edit_message_text(
            "👥 <b>Список пользователей</b>\n\nНикого нет.",
            reply_markup=get_admin_users_keyboard(),
            parse_mode='HTML'
        )
        return

    text = f"👥 <b>Список пользователей</b> (Страница {page + 1}/{total_pages})\n\n"
    buttons = []
    
    for i, user in enumerate(users, 1):
        name = user.get('first_name') or user.get('username') or 'Пользователь'
        user_id = user.get('user_id')
        rep = user.get('reputation', 0)
        is_banned = user.get('is_banned', 0)
        ban_emoji = "🔒" if is_banned else ""
        text += f"{i}. {ban_emoji} <b>{name}</b> (ID: <code>{user_id}</code>) - ⭐ {rep}\n"
        # Добавляем кнопку для каждого пользователя
        buttons.append([InlineKeyboardButton(
            f"{i}. {name} (⭐ {rep})",
            callback_data=f"admin_user_profile_{user_id}"
        )])
    
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton("⬅️ Назад", callback_data=f"admin_user_list_{page-1}"))
    nav_buttons.append(InlineKeyboardButton(f"[{page+1}/{total_pages}]", callback_data="admin_user_list_info"))
    if page < total_pages - 1:
        nav_buttons.append(InlineKeyboardButton("➡️ Вперед", callback_data=f"admin_user_list_{page+1}"))
    if nav_buttons:
        buttons.append(nav_buttons)
    buttons.append([InlineKeyboardButton("⬅️ Назад", callback_data="admin_users")])

    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode='HTML'
    )


async def show_group_list(query):
    groups = await db.get_all_groups()

    if not groups:
        try:
            if query.message.photo:
                await query.delete_message()
                await query.message.reply_text(
                    "💬 <b>Управление группами</b>\n\nГрупп нет.",
                    reply_markup=get_admin_groups_keyboard(),
                    parse_mode='HTML'
                )
            else:
                await query.edit_message_text(
                    "💬 <b>Управление группами</b>\n\nГрупп нет.",
                    reply_markup=get_admin_groups_keyboard(),
                    parse_mode='HTML'
                )
        except Exception as e:
            logger.error(f"не показалось: {e}")
        return

    text = "💬 <b>Список групп</b>\n\n"
    buttons = []
    
    for i, group in enumerate(groups[:20], 1):
        title = group.get('group_title', 'Без названия')
        group_id = group.get('group_id')
        rep_limit = group.get('rep_limit_per_day', 10)
        cooldown = group.get('cooldown_minutes', 15)
        text += f"{i}. <b>{title}</b>\n   ID: <code>{group_id}</code>\n   Лимит: {rep_limit}/день | КД: {cooldown} мин\n\n"
        # Добавляем кнопку для каждой группы
        buttons.append([InlineKeyboardButton(
            f"{i}. {title}",
            callback_data=f"admin_group_info_{group_id}"
        )])

    buttons.append([InlineKeyboardButton("⬅️ Назад", callback_data="admin_groups")])
    
    try:
        if query.message.photo:
            await query.delete_message()
            await query.message.reply_text(
                text,
                reply_markup=InlineKeyboardMarkup(buttons),
                parse_mode='HTML'
            )
        else:
            await query.edit_message_text(
                text,
                reply_markup=InlineKeyboardMarkup(buttons),
                parse_mode='HTML'
            )
    except Exception as e:
        logger.error(f"не показалось: {e}")


async def show_recent_logs(query, limit: int = 50):
    logs = await db.get_logs(limit=limit)

    if not logs:
        await query.edit_message_text(
            "📁 <b>Логи</b>\n\nПусто.",
            reply_markup=get_admin_logs_keyboard(),
            parse_mode='HTML'
        )
        return

    text = f"📁 <b>Последние {limit} логов</b>\n\n"
    
    if not logs:
        text += "Пусто."
    else:
        for log in logs[:50]:
            username = log.get('username') or log.get('first_name') or 'Неизвестно'
            action = log.get('action_type', 'unknown')
            created = log.get('created_at', '')
            
            # Форматирование даты
            if created:
                try:
                    from datetime import datetime
                    dt = datetime.fromisoformat(created.replace('Z', '+00:00'))
                    date_str = dt.strftime('%d.%m.%Y %H:%M')
                except:
                    date_str = created[:16] if len(created) > 16 else created[:10]
            else:
                date_str = 'Неизвестно'
            
            # Перевод типов действий
            action_translations = {
                'rep_plus': '✅ +реп',
                'rep_minus': '❌ -реп',
                'admin_ban': '🔒 Бан',
                'admin_unban': '🔓 Разбан',
                'anti_spam_detected': '⚠️ Анти-спам'
            }
            action_display = action_translations.get(action, action)
            
            text += f"• <b>{username}</b>: {action_display} ({date_str})\n"

    if len(text) > 4000:
        text = text[:3900] + "\n\n... (показаны первые записи)"

    await query.edit_message_text(
        text,
        reply_markup=get_admin_logs_keyboard(),
        parse_mode='HTML'
    )


async def show_admin_user_profile(query, user_id: int):
    profile = await db.get_user_profile(user_id)
    if not profile:
        await query.edit_message_text("❌ Нет в базе.")
        return

    name = profile.get('first_name') or profile.get('username') or 'Пользователь'
    username = profile.get('username')
    reputation = profile.get('reputation', 0)
    plus_reps = profile.get('plus_reps', 0)
    minus_reps = profile.get('minus_reps', 0)
    total_reps = plus_reps + minus_reps
    is_banned = profile.get('is_banned', 0)
    can_give_rep = profile.get('can_give_rep', 1)
    created_at = profile.get('created_at', 'Неизвестно')
    
    # Форматирование даты
    date_str = created_at[:10] if len(str(created_at)) > 10 else str(created_at)

    ban_status = "❌ Забанен" if is_banned else "✅ Активен"
    rep_status = "✅ Может" if can_give_rep else "❌ Не может"

    # Вычисляем проценты
    if total_reps > 0:
        plus_percent = (plus_reps / total_reps) * 100
        minus_percent = (minus_reps / total_reps) * 100
    else:
        plus_percent = 0.0
        minus_percent = 0.0

    text = (
        f"👤 <b>Профиль пользователя (Админ)</b>\n\n"
    )
    
    # Сначала статистика
    text += f"<blockquote>🏆 {total_reps} шт. · {plus_percent:.1f}% положительных ·\n{minus_percent:.1f}% отрицательных</blockquote>\n\n"
    
    # Затем имя
    if username:
        text += f"👤 Имя: <a href='tg://user?id={user_id}'><b>{name}</b></a>\n"
    else:
        text += f"👤 Имя: <b>{name}</b>\n"
    
    text += f"🆔 ID: <code>{user_id}</code>\n"
    text += (
        f"📅 Регистрация: {date_str}\n\n"
        f"🔒 Статус: {ban_status}\n"
        f"📝 Может ставить репутацию: {rep_status}"
    )

    keyboard = [
        [
            InlineKeyboardButton("📊 Статистика", callback_data=f"admin_user_stats_{user_id}"),
            InlineKeyboardButton("📜 История", callback_data=f"admin_user_history_{user_id}")
        ]
    ]
    
    if is_banned:
        keyboard.append([InlineKeyboardButton("🔓 Разбанить", callback_data=f"admin_user_unban_{user_id}")])
    else:
        keyboard.append([InlineKeyboardButton("🔒 Забанить", callback_data=f"admin_user_ban_{user_id}")])

    keyboard.append([InlineKeyboardButton("⬅️ Назад", callback_data="admin_users")])

    try:
        if query.message.photo:
            await query.delete_message()
            await query.message.reply_text(
                text,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )
        else:
            await query.edit_message_text(
                text,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='HTML'
            )
    except Exception as e:
        logger.error(f"не показалось: {e}")
        await query.answer("❌ Не загрузилось", show_alert=True)


async def ban_user(query, user_id: int):
    import aiosqlite
    admin_id = query.from_user.id
    
    async with aiosqlite.connect(db.db_path) as conn:
        await conn.execute(
            'UPDATE users SET is_banned = 1, can_give_rep = 0 WHERE user_id = ?',
            (user_id,)
        )
        # Логирование
        await conn.execute('''
            INSERT INTO history_logs (user_id, action_type, target_user_id, details)
            VALUES (?, ?, ?, ?)
        ''', (admin_id, 'admin_ban', user_id, f'Забанен {user_id}'))
        await conn.commit()

    profile = await db.get_user_profile(user_id)
    name = profile.get('first_name') or profile.get('username') or 'Пользователь' if profile else f"ID {user_id}"
    
    await query.edit_message_text(
        f"✅ Пользователь <b>{name}</b> (ID: <code>{user_id}</code>) забанен.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("👤 Профиль", callback_data=f"admin_user_profile_{user_id}")],
            [InlineKeyboardButton("⬅️ Назад", callback_data="admin_users")]
        ]),
        parse_mode='HTML'
    )


async def unban_user(query, user_id: int):
    import aiosqlite
    admin_id = query.from_user.id
    
    async with aiosqlite.connect(db.db_path) as conn:
        await conn.execute(
            'UPDATE users SET is_banned = 0, can_give_rep = 1 WHERE user_id = ?',
            (user_id,)
        )
        # Логирование
        await conn.execute('''
            INSERT INTO history_logs (user_id, action_type, target_user_id, details)
            VALUES (?, ?, ?, ?)
        ''', (admin_id, 'admin_unban', user_id, f'Разбанен {user_id}'))
        await conn.commit()

    profile = await db.get_user_profile(user_id)
    name = profile.get('first_name') or profile.get('username') or 'Пользователь' if profile else f"ID {user_id}"
    
    await query.edit_message_text(
        f"✅ Пользователь <b>{name}</b> (ID: <code>{user_id}</code>) разбанен.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("👤 Профиль", callback_data=f"admin_user_profile_{user_id}")],
            [InlineKeyboardButton("⬅️ Назад", callback_data="admin_users")]
        ]),
        parse_mode='HTML'
    )


async def handle_admin_search_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    user = update.effective_user
    if not await db.is_admin(user.id):
        return

    # Проверяем флаги - если ни один не установлен, не обрабатываем
    waiting_for_logs_user = context.user_data.get('admin_waiting_for_logs_user', False)
    waiting_for_logs_group = context.user_data.get('admin_waiting_for_logs_group', False)
    waiting_for_search = context.user_data.get('admin_waiting_for_search', False)
    
    if not (waiting_for_logs_user or waiting_for_logs_group or waiting_for_search):
        return

    # Проверяем, ожидаем ли мы поиск пользователя для логов
    if waiting_for_logs_user:
        text = update.message.text.strip()
        user_id = None

        try:
            user_id = int(text)
        except ValueError:
            # Попытка найти по username
            if text.startswith('@'):
                text = text[1:]
            profile = await db.find_user_by_username(text)
            if profile:
                user_id = profile.get('user_id')
            else:
                await update.message.reply_text("❌ Нет в базе. ID или @username.")
                context.user_data['admin_waiting_for_logs_user'] = False
                return
        else:
            profile = await db.get_user_profile(user_id)
        
        if not profile:
            await update.message.reply_text("❌ Нет в базе.")
            context.user_data['admin_waiting_for_logs_user'] = False
            return

        # Показать логи пользователя
        logs = await db.get_logs(limit=50, user_id=user_id)
        await show_filtered_logs(update, logs, f"логи пользователя {user_id}")
        context.user_data['admin_waiting_for_logs_user'] = False
        return

    # Проверяем, ожидаем ли мы поиск группы для логов
    if waiting_for_logs_group:
        text = update.message.text.strip()
        try:
            group_id = int(text)
            logs = await db.get_logs(limit=50, group_id=group_id)
            await show_filtered_logs(update, logs, f"логи группы {group_id}")
            context.user_data['admin_waiting_for_logs_group'] = False
        except ValueError:
            await update.message.reply_text("❌ ID группы — число.")
            context.user_data['admin_waiting_for_logs_group'] = False
        return

    # Обычный поиск пользователя
    if not waiting_for_search:
        return

    text = update.message.text.strip()
    if not text:
        await update.message.reply_text("❌ ID или @username.")
        return
    
    user_id = None

    try:
        user_id = int(text)
        profile = await db.get_user_profile(user_id)
    except ValueError:
        # Попытка найти по username
        search_username = text.lstrip('@')  # Убираем @ если есть
        profile = await db.find_user_by_username(search_username)
        if profile:
            user_id = profile.get('user_id')
        else:
            await update.message.reply_text(
                f"❌ @{search_username} нет в базе.\n"
                "ID (число) или @username — юзер должен быть знаком боту.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("⬅️ Назад", callback_data="admin_users")]
                ])
            )
            context.user_data['admin_waiting_for_search'] = False
            return
    
    if not profile:
        await update.message.reply_text("❌ Нет в базе.")
        context.user_data['admin_waiting_for_search'] = False
        return

    # Показать профиль через сообщение
    name = profile.get('first_name') or profile.get('username') or 'Пользователь'
    reputation = profile.get('reputation', 0)
    is_banned = profile.get('is_banned', 0)
    can_give_rep = profile.get('can_give_rep', 1)

    ban_status = "❌ Забанен" if is_banned else "✅ Активен"
    rep_status = "✅ Может" if can_give_rep else "❌ Не может"

    text = (
        f"👤 Профиль пользователя (Админ)\n\n"
        f"Имя: {name}\n"
        f"ID: {user_id}\n"
        f"⭐ Репутация: {reputation}\n"
        f"Статус: {ban_status}\n"
        f"Может ставить репутацию: {rep_status}"
    )

    keyboard = []
    if is_banned:
        keyboard.append([InlineKeyboardButton("🔓 Разбанить", callback_data=f"admin_user_unban_{user_id}")])
    else:
        keyboard.append([InlineKeyboardButton("🔒 Забанить", callback_data=f"admin_user_ban_{user_id}")])

    keyboard.append([InlineKeyboardButton("⬅️ Назад", callback_data="admin_users")])

    await update.message.reply_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='HTML'
    )
    context.user_data['admin_waiting_for_search'] = False


async def show_filtered_logs(update: Update, logs: list, title: str):
    if not logs:
        await update.message.reply_text(
            f"📁 <b>{title}</b>\n\nПусто.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data="admin_logs")]
            ]),
            parse_mode='HTML'
        )
        return

    text = f"📁 <b>{title}</b>\n\n"
    
    for log in logs[:50]:
        username = log.get('username') or log.get('first_name') or 'Неизвестно'
        action = log.get('action_type', 'unknown')
        created = log.get('created_at', '')
        
        # Форматирование даты
        if created:
            try:
                from datetime import datetime
                dt = datetime.fromisoformat(created.replace('Z', '+00:00'))
                date_str = dt.strftime('%d.%m.%Y %H:%M')
            except:
                date_str = created[:16] if len(created) > 16 else created[:10]
        else:
            date_str = 'Неизвестно'
        
        # Перевод типов действий
        action_translations = {
            'rep_plus': '✅ +реп',
            'rep_minus': '❌ -реп',
            'admin_ban': '🔒 Бан',
            'admin_unban': '🔓 Разбан',
            'anti_spam_detected': '⚠️ Анти-спам'
        }
        action_display = action_translations.get(action, action)
        
        text += f"• <b>{username}</b>: {action_display} ({date_str})\n"

    if len(text) > 4000:
        text = text[:3900] + "\n\n... (показаны первые записи)"

    await update.message.reply_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Назад", callback_data="admin_logs")]
        ]),
        parse_mode='HTML'
    )


async def show_broadcast_menu(query, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "📢 <b>Рассылка</b>\n\n"
        "Тип:\n"
        "📝 Текст | 📷 Фото | 🎬 Видео\n\n"
        "Потом можно добавить кнопку."
    )
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📝 Только текст", callback_data="admin_broadcast_text")],
        [InlineKeyboardButton("📷 Фото", callback_data="admin_broadcast_photo")],
        [InlineKeyboardButton("🎬 Видео", callback_data="admin_broadcast_video")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="admin_main")]
    ])
    
    chat_id = query.message.chat_id
    
    try:
        if query.message.photo or query.message.video:
            await query.delete_message()
            await context.bot.send_message(chat_id=chat_id, text=text, reply_markup=keyboard, parse_mode='HTML')
        else:
            await query.edit_message_text(text, reply_markup=keyboard, parse_mode='HTML')
    except Exception as e:
        logger.error(f"не показалось: {e}")
        try:
            await context.bot.send_message(chat_id=chat_id, text=text, reply_markup=keyboard, parse_mode='HTML')
        except:
            pass


async def show_broadcast_preview(query, context: ContextTypes.DEFAULT_TYPE):
    text = context.user_data.get('broadcast_text', '')
    photo = context.user_data.get('broadcast_photo')
    video = context.user_data.get('broadcast_video')
    button_text = context.user_data.get('broadcast_button_text')
    button_url = context.user_data.get('broadcast_button_url')
    
    # Сохраняем chat_id до удаления сообщения
    chat_id = query.message.chat_id
    
    # Формируем клавиатуру предпросмотра
    preview_buttons = []
    
    # Кнопка пользовательская (если есть)
    if button_text and button_url:
        preview_buttons.append([InlineKeyboardButton(button_text, url=button_url)])
    
    # Кнопки управления
    if button_text:
        preview_buttons.append([
            InlineKeyboardButton("✏️ Изменить кнопку", callback_data="admin_broadcast_add_button"),
            InlineKeyboardButton("🗑 Удалить кнопку", callback_data="admin_broadcast_remove_button")
        ])
    else:
        preview_buttons.append([InlineKeyboardButton("🔘 Добавить кнопку", callback_data="admin_broadcast_add_button")])
    
    preview_buttons.append([InlineKeyboardButton("✅ Отправить рассылку", callback_data="admin_broadcast_send")])
    preview_buttons.append([InlineKeyboardButton("⬅️ Назад", callback_data="admin_broadcast")])
    
    keyboard = InlineKeyboardMarkup(preview_buttons)
    
    if not text and not photo and not video:
        try:
            if query.message.photo or query.message.video:
                await query.delete_message()
                await context.bot.send_message(
                    chat_id=chat_id,
                    text="❌ Нечего рассылать. Выбери тип и отправь контент.",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("⬅️ Назад", callback_data="admin_broadcast")]
                    ])
                )
            else:
                await query.edit_message_text(
                    "❌ Нечего рассылать. Выбери тип и отправь контент.",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("⬅️ Назад", callback_data="admin_broadcast")]
                    ])
                )
        except:
            pass
        return
    
    preview_header = "👁 <b>Предпросмотр рассылки</b>\n\n"
    
    # Информация о кнопке
    button_info = ""
    if button_text and button_url:
        button_info = f"\n\n🔘 <b>Кнопка:</b> {button_text}"
    
    try:
        # Определяем, нужно ли удалять сообщение
        need_delete = query.message.photo or query.message.video
        
        if video:
            full_caption = preview_header + (text or "") + button_info
            if need_delete:
                await query.delete_message()
            await context.bot.send_video(
                chat_id=chat_id,
                video=video,
                caption=full_caption,
                reply_markup=keyboard,
                parse_mode='HTML'
            )
        elif photo:
            full_caption = preview_header + (text or "") + button_info
            if need_delete:
                await query.delete_message()
            await context.bot.send_photo(
                chat_id=chat_id,
                photo=photo,
                caption=full_caption,
                reply_markup=keyboard,
                parse_mode='HTML'
            )
        else:
            full_text = preview_header + text + button_info
            if need_delete:
                await query.delete_message()
                await context.bot.send_message(chat_id=chat_id, text=full_text, reply_markup=keyboard, parse_mode='HTML')
            else:
                await query.edit_message_text(full_text, reply_markup=keyboard, parse_mode='HTML')
    except Exception as e:
        logger.error(f"не показался предпросмотр: {e}")
        try:
            preview_text = preview_header + (text or "(медиа)") + button_info
            await context.bot.send_message(
                chat_id=chat_id,
                text=preview_text,
                reply_markup=keyboard,
                parse_mode='HTML'
            )
        except Exception as e2:
            logger.error(f"fallback предпросмотра: {e2}")


async def handle_admin_broadcast_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    user = update.effective_user
    if not user:
        return
    
    if not await db.is_admin(user.id):
        return

    # Проверяем флаг добавления кнопки
    if context.user_data.get('admin_waiting_for_button', False):
        context.user_data['admin_waiting_for_button'] = False
        text = update.message.text or ""
        
        if '|' in text:
            parts = text.split('|', 1)
            button_text = parts[0].strip()
            button_url = parts[1].strip()
            
            if button_text and button_url:
                if not button_url.startswith(('http://', 'https://', 'tg://')):
                    button_url = 'https://' + button_url
                
                context.user_data['broadcast_button_text'] = button_text
                context.user_data['broadcast_button_url'] = button_url
                
                # Показываем предпросмотр с кнопкой
                await update.message.reply_text(
                    f"✅ Кнопка добавлена:\n<b>{button_text}</b> → {button_url}\n\n"
                    "Жми Предпросмотр.",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("👁 Предпросмотр", callback_data="admin_broadcast_preview")],
                        [InlineKeyboardButton("⬅️ Назад", callback_data="admin_broadcast")]
                    ]),
                    parse_mode='HTML'
                )
                return
        
        await update.message.reply_text(
            "❌ Формат: <code>Текст кнопки | URL</code>",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔄 Попробовать снова", callback_data="admin_broadcast_add_button")],
                [InlineKeyboardButton("⬅️ Назад", callback_data="admin_broadcast_preview")]
            ]),
            parse_mode='HTML'
        )
        return

    # Проверяем флаг рассылки - если не установлен, не обрабатываем
    if not context.user_data.get('admin_waiting_for_broadcast', False):
        return

    broadcast_type = context.user_data.get('broadcast_type', 'text')
    
    # Получаем контент в зависимости от типа
    text = update.message.caption or update.message.text or ""
    photo_file_id = None
    video_file_id = None
    
    if update.message.photo:
        photo_file_id = update.message.photo[-1].file_id
    if update.message.video:
        video_file_id = update.message.video.file_id

    # Проверяем соответствие типу
    if broadcast_type == 'text' and not text:
        await update.message.reply_text(
            "❌ Нужен текст.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data="admin_broadcast")]
            ])
        )
        return
    
    if broadcast_type == 'photo' and not photo_file_id:
        await update.message.reply_text(
            "❌ Нужно фото.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data="admin_broadcast")]
            ])
        )
        return
    
    if broadcast_type == 'video' and not video_file_id:
        await update.message.reply_text(
            "❌ Нужно видео.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data="admin_broadcast")]
            ])
        )
        return

    # Сохраняем данные для рассылки
    context.user_data['broadcast_text'] = text
    context.user_data['broadcast_photo'] = photo_file_id
    context.user_data['broadcast_video'] = video_file_id
    context.user_data['admin_waiting_for_broadcast'] = False
    
    # Показываем предпросмотр
    preview_header = "👁 <b>Предпросмотр рассылки</b>\n\n"
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔘 Добавить кнопку", callback_data="admin_broadcast_add_button")],
        [InlineKeyboardButton("✅ Отправить рассылку", callback_data="admin_broadcast_send")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="admin_broadcast")]
    ])
    
    if video_file_id:
        await update.message.reply_video(
            video=video_file_id,
            caption=preview_header + (text or ""),
            reply_markup=keyboard,
            parse_mode='HTML'
        )
    elif photo_file_id:
        await update.message.reply_photo(
            photo=photo_file_id,
            caption=preview_header + (text or ""),
            reply_markup=keyboard,
            parse_mode='HTML'
        )
    else:
        await update.message.reply_text(
            preview_header + text,
            reply_markup=keyboard,
            parse_mode='HTML'
        )


async def handle_admin_broadcast_send(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query:
        return

    await query.answer("Запускаю рассылку...")
    user = query.from_user

    if not await db.is_admin(user.id):
        await query.edit_message_text("❌ У вас нет прав администратора.")
        return

    # Получаем сохраненные данные
    text = context.user_data.get('broadcast_text', '')
    photo_file_id = context.user_data.get('broadcast_photo')
    video_file_id = context.user_data.get('broadcast_video')
    button_text = context.user_data.get('broadcast_button_text')
    button_url = context.user_data.get('broadcast_button_url')

    if not text and not photo_file_id and not video_file_id:
        await query.edit_message_text("❌ Нечего рассылать.")
        return

    # Получаем всех пользователей
    all_users = await db.get_all_users_for_broadcast()

    if not all_users:
        await query.edit_message_text("❌ Никого нет.")
        return

    # Формируем клавиатуру с кнопкой (если есть)
    keyboard = None
    if button_text and button_url:
        keyboard = InlineKeyboardMarkup([[InlineKeyboardButton(button_text, url=button_url)]])

    # Обновляем сообщение о начале рассылки
    try:
        if query.message.photo or query.message.video:
            await query.delete_message()
            status_msg = await query.message.reply_text(
                f"📢 <b>Рассылка начата</b>\n\n"
                f"Отправка сообщения {len(all_users)} пользователям...\n"
                f"⏳ Прогресс: 0/{len(all_users)}",
                parse_mode='HTML'
            )
        else:
            await query.edit_message_text(
                f"📢 <b>Рассылка начата</b>\n\n"
                f"Отправка сообщения {len(all_users)} пользователям...\n"
                f"⏳ Прогресс: 0/{len(all_users)}",
                parse_mode='HTML'
            )
            status_msg = query.message
    except Exception as e:
        logger.error(f"не обновилось: {e}")
        status_msg = await query.message.reply_text(
            f"📢 <b>Рассылка начата</b>\n\n"
            f"Отправка сообщения {len(all_users)} пользователям...",
            parse_mode='HTML'
        )

    success_count = 0
    failed_count = 0
    total = len(all_users)

    for i, user_data in enumerate(all_users):
        user_id = user_data.get('user_id')
        if not user_id or user_id < 0:  # Пропускаем временные ID
            continue

        try:
            if video_file_id:
                await context.bot.send_video(
                    chat_id=user_id,
                    video=video_file_id,
                    caption=text if text else None,
                    reply_markup=keyboard,
                    parse_mode='HTML' if text else None
                )
            elif photo_file_id:
                await context.bot.send_photo(
                    chat_id=user_id,
                    photo=photo_file_id,
                    caption=text if text else None,
                    reply_markup=keyboard,
                    parse_mode='HTML' if text else None
                )
            else:
                await context.bot.send_message(
                    chat_id=user_id,
                    text=text,
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
            success_count += 1
        except Exception as e:
            failed_count += 1
            logger.debug(f"не ушло пользователю {user_id}: {e}")
        
        # Обновляем прогресс каждые 10 сообщений
        if (i + 1) % 10 == 0:
            try:
                await status_msg.edit_text(
                    f"📢 <b>Рассылка в процессе</b>\n\n"
                    f"⏳ Прогресс: {i + 1}/{total}\n"
                    f"✅ Успешно: {success_count}\n"
                    f"❌ Ошибок: {failed_count}",
                    parse_mode='HTML'
                )
            except:
                pass

    # Очищаем данные рассылки
    context.user_data['broadcast_text'] = None
    context.user_data['broadcast_photo'] = None
    context.user_data['broadcast_video'] = None
    context.user_data['broadcast_button_text'] = None
    context.user_data['broadcast_button_url'] = None

    # Результат
    result_text = (
        f"✅ <b>Рассылка завершена</b>\n\n"
        f"📊 <b>Статистика:</b>\n"
        f"├ Всего пользователей: <b>{total}</b>\n"
        f"├ ✅ Успешно: <b>{success_count}</b>\n"
        f"└ ❌ Ошибок: <b>{failed_count}</b>\n\n"
        f"📈 Процент доставки: <b>{(success_count/total*100):.1f}%</b>" if total > 0 else "✅ <b>Рассылка завершена</b>"
    )
    
    try:
        await status_msg.edit_text(
            result_text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📢 Новая рассылка", callback_data="admin_broadcast")],
                [InlineKeyboardButton("⬅️ В админ-панель", callback_data="admin_main")]
            ]),
            parse_mode='HTML'
        )
    except:
        await query.message.reply_text(
            result_text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📢 Новая рассылка", callback_data="admin_broadcast")],
                [InlineKeyboardButton("⬅️ В админ-панель", callback_data="admin_main")]
            ]),
            parse_mode='HTML'
        )


async def handle_admin_broadcast_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await handle_admin_broadcast_send(update, context)


# legacy, пока оставляем
async def _old_broadcast_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """старый confirm"""
    query = update.callback_query
    if not query:
        return

    await query.answer()
    user = query.from_user

    if not await db.is_admin(user.id):
        await query.edit_message_text("❌ У вас нет прав администратора.")
        return

    # Получаем сохраненные данные
    text = context.user_data.get('broadcast_text', '')
    photo_file_id = context.user_data.get('broadcast_photo')

    if not text and not photo_file_id:
        await query.edit_message_text("❌ Нечего рассылать.")
        return

    # Получаем всех пользователей
    all_users = await db.get_all_users_for_broadcast()

    if not all_users:
        await query.edit_message_text("❌ Никого нет.")
        return

    success_count = 0
    failed_count = 0

    for user_data in all_users:
        user_id = user_data.get('user_id')
        if not user_id or user_id < 0:
            continue

        try:
            if photo_file_id:
                await context.bot.send_photo(
                    chat_id=user_id,
                    photo=photo_file_id,
                    caption=text if text else None,
                    parse_mode='HTML' if text else None
                )
            else:
                await context.bot.send_message(
                    chat_id=user_id,
                    text=text,
                    parse_mode='HTML'
                )
            success_count += 1
        except Exception as e:
            failed_count += 1

    # Результат
    result_text = (
        f"✅ <b>Рассылка завершена</b>\n\n"
        f"✅ Успешно отправлено: <b>{success_count}</b>\n"
        f"❌ Ошибок: <b>{failed_count}</b>\n"
        f"📊 Всего пользователей: <b>{len(all_users)}</b>"
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅️ Назад", callback_data="admin_main")]
    ])

    try:
        # Проверяем тип текущего сообщения
        if query.message.photo:
            # Если сообщение с фото, удаляем его и отправляем новое текстовое
            try:
                await query.delete_message()
                await query.message.reply_text(
                    result_text,
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
            except Exception as e:
                logger.error(f"не удалилось фото: {e}")
                # Если не получилось удалить, пробуем изменить caption
                try:
                    await query.edit_message_caption(
                        caption=result_text,
                        reply_markup=keyboard,
                        parse_mode='HTML'
                    )
                except Exception as e2:
                    logger.error(f"не изменился caption: {e2}")
                    # Если и это не получилось, отправляем новое сообщение
                    await query.message.reply_text(
                        result_text,
                        reply_markup=keyboard,
                        parse_mode='HTML'
                    )
        else:
            await query.edit_message_text(
                result_text,
                reply_markup=keyboard,
                parse_mode='HTML'
            )
    except Exception as e:
        logger.error(f"не обновилось: {e}")
        try:
            await query.message.reply_text(
                result_text,
                reply_markup=keyboard,
                parse_mode='HTML'
            )
        except:
            pass

    # Очищаем данные
    context.user_data.pop('broadcast_text', None)
    context.user_data.pop('broadcast_photo', None)


async def show_admin_user_statistics(query, user_id: int):
    """Показать статистику пользователя в админ-панели"""
    from handlers import menu
    stats = await db.get_user_statistics(user_id)
    profile = await db.get_user_profile(user_id)

    received = stats.get('received', {})
    given = stats.get('given', {})

    plus_received = received.get('plus_received', 0) or 0
    minus_received = received.get('minus_received', 0) or 0
    plus_given = given.get('plus_given', 0) or 0
    minus_given = given.get('minus_given', 0) or 0
    
    total_received = received.get('total_received', 0) or 0
    total_given = given.get('total_given', 0) or 0
    
    name = profile.get('first_name') or profile.get('username') or 'Пользователь' if profile else 'Неизвестно'
    
    text = (
        f"📊 <b>Статистика пользователя</b>\n\n"
        f"👤 Пользователь: <b>{name}</b> (ID: <code>{user_id}</code>)\n\n"
        f"📥 <b>Получено:</b> Всего - <b>{total_received}</b> Шт. +Реп {plus_received}/-реп {minus_received}\n"
        f"📤 <b>Поставлено:</b> Всего - <b>{total_given}</b> Шт. +Реп {plus_given}/-реп {minus_given}"
    )

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("👤 Профиль", callback_data=f"admin_user_profile_{user_id}"),
            InlineKeyboardButton("📜 История", callback_data=f"admin_user_history_{user_id}")
        ],
        [InlineKeyboardButton("⬅️ Назад", callback_data="admin_users")]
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


async def show_admin_user_history(query, user_id: int):
    """Показать историю репутаций пользователя в админ-панели"""
    from handlers import menu
    profile = await db.get_user_profile(user_id)
    name = profile.get('first_name') or profile.get('username') or 'Пользователь' if profile else 'Неизвестно'
    
    # Используем функцию из menu.py для показа истории
    await menu.show_history(query, user_id, page=0, return_to="admin_users")


async def show_group_info(query, group_id: int):
    """Показать информацию о группе"""
    group = await db.get_or_create_group(group_id, "Unknown")
    
    title = group.get('group_title', 'Без названия')
    rep_limit = group.get('rep_limit_per_day', 10)
    cooldown = group.get('cooldown_minutes', 15)
    notifications_enabled = group.get('notifications_enabled', 1)
    notification_type = group.get('notification_type', 'both')
    
    # Получаем статистику группы
    import aiosqlite
    async with aiosqlite.connect(db.db_path) as conn:
        async with conn.execute('''
            SELECT COUNT(*) FROM reputation WHERE group_id = ?
        ''', (group_id,)) as cursor:
            total_reps = (await cursor.fetchone())[0] or 0
        
        async with conn.execute('''
            SELECT COUNT(DISTINCT from_user_id) FROM reputation WHERE group_id = ?
        ''', (group_id,)) as cursor:
            active_users = (await cursor.fetchone())[0] or 0
    
    text = (
        f"💬 <b>Информация о группе</b>\n\n"
        f"📝 Название: <b>{title}</b>\n"
        f"🆔 ID: <code>{group_id}</code>\n\n"
        f"⚙️ <b>Настройки:</b>\n"
        f"   Лимит репутаций: <b>{rep_limit}</b> в день\n"
        f"   Кулдаун: <b>{cooldown}</b> минут\n"
        f"   Уведомления: {'✅ Включены' if notifications_enabled else '❌ Выключены'}\n"
        f"   Тип уведомлений: <b>{notification_type}</b>\n\n"
        f"📊 <b>Статистика:</b>\n"
        f"   Всего репутаций: <b>{total_reps}</b>\n"
        f"   Активных пользователей: <b>{active_users}</b>"
    )
    
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅️ Назад", callback_data="admin_groups")]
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

