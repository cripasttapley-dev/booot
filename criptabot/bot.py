import logging
import re
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from apps.core.config import BOT_TOKEN, REQUIRED_GROUPS
from apps.core.logging_config import setup_logging
from apps.core.subscription import check_user_subscription, show_subscription_required
from apps.core.utils import safe_reply_text
from apps.core.models import Database
from handlers import reputation, menu, admin

setup_logging()
logger = logging.getLogger(__name__)


async def handle_check_subscription(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query:
        return
    
    user = query.from_user
    if not user:
        return
    
    await query.answer("Проверяю...")
    
    is_subscribed, not_subscribed = await check_user_subscription(context.bot, user.id)
    
    if is_subscribed:
        try:
            await query.edit_message_text("✅ Всё ок, подписки есть.")
        except Exception:
            pass
        from telegram import Update as TelegramUpdate
        temp_update = TelegramUpdate(update_id=update.update_id, callback_query=query)
        await menu.show_main_menu(temp_update, context)
    else:
        await show_subscription_required(update, context, not_subscribed)


async def show_user_reviews_by_username(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int, username: str):
    db = Database()
    
    profile = await db.get_user_profile(user_id)
    if not profile:
        await update.message.reply_text(
            f"❌ @{username} нет в базе. Отзывов пока нет."
        )
        return
    
    total_count = await db.get_reputation_history_count(user_id)
    
    if total_count == 0:
        await update.message.reply_text(
            f"👤 <b>Отзывы пользователя @{username}</b>\n\n"
            "Отзывов пока нет.",
            parse_mode='HTML'
        )
        return
    
    from handlers.menu import show_history
    
    class MockCallbackQuery:
        def __init__(self, bot, chat_id, from_user, message):
            self.bot = bot
            self.chat_id = chat_id
            self.from_user = from_user
            self.data = f"history_page_{user_id}_0"
            self.id = "mock_callback_id"
            self._message = message
        
        @property
        def message(self):
            return self._message
        
        async def answer(self, text=None, show_alert=False):
            pass
        
        async def delete_message(self):
            pass
        
        async def edit_message_text(self, text, reply_markup=None, parse_mode=None):
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )
    
    mock_query = MockCallbackQuery(context.bot, update.message.chat_id, update.effective_user, update.message)
    
    try:
        await show_history(mock_query, context, user_id, page=0, return_to="menu_main")
    except Exception as e:
        logger.error(f"не загрузились отзывы @{username}: {e}", exc_info=True)
        await update.message.reply_text(
            "❌ Не загрузились отзывы. Попробуй позже."
        )


async def handle_info_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query:
        return
    
    user = query.from_user
    if not user:
        return
    
    try:
        target_user_id = int(query.data.split("_")[-1])
    except (ValueError, IndexError):
        await query.answer("❌ Кривой запрос", show_alert=True)
        return
    
    await query.answer("Открываю...")
    
    try:
        db = Database()
        
        profile = await db.get_user_profile(target_user_id)
        if not profile:
            await query.answer("❌ Нет в базе", show_alert=True)
            return
        
        from handlers.menu import show_history
        
        class MockCallbackQuery:
            def __init__(self, bot, chat_id, from_user):
                self.bot = bot
                self.chat_id = chat_id
                self.from_user = from_user
                self.data = f"history_page_{target_user_id}_0"
                self.id = "mock_callback_id"
                self._sent_message = None
            
            @property
            def message(self):
                if not self._sent_message:
                    class MockMessage:
                        def __init__(self, chat_id):
                            self.chat_id = chat_id
                            self.photo = None
                            self.video = None
                    
                    self._sent_message = MockMessage(self.chat_id)
                return self._sent_message
            
            async def answer(self, text=None, show_alert=False):
                pass
            
            async def delete_message(self):
                if self._sent_message:
                    try:
                        await self.bot.delete_message(chat_id=self.chat_id, message_id=None)
                    except Exception:
                        pass
        
        mock_query = MockCallbackQuery(context.bot, user.id, user)
        
        await show_history(mock_query, context, target_user_id, page=0, return_to="menu_main")
        
    except Exception as e:
        logger.error(f"не отправилась история: {e}", exc_info=True)
        try:
            await query.answer("❌ Напиши боту в ЛС, потом откроется.", show_alert=True)
        except Exception:
            pass


async def start_command(update: Update, context):
    user = update.effective_user
    chat = update.effective_chat

    if not user:
        return

    db = Database()
    
    start_param = None
    if update.message and update.message.text:
        parts = update.message.text.split(' ', 1)
        if len(parts) > 1:
            start_param = parts[1].strip()
    
    if start_param and start_param.startswith('showreviews_'):
        username = start_param.replace('showreviews_', '')
        if username:
            profile = await db.find_user_by_username(username.lower())
            if profile:
                user_id = profile.get('user_id')
                if user_id:
                    await show_user_reviews_by_username(update, context, user_id, username)
                    return
            else:
                await update.message.reply_text(
                    f"❌ @{username} нет в базе. Отзывов пока нет."
                )
                return

    await db.get_or_create_user(
        user.id,
        user.username,
        user.first_name,
        user.last_name
    )
    
    if user.username:
        temp_profile = await db.find_user_by_username(user.username)
        if temp_profile and temp_profile.get('user_id', 0) < 0:
            await db.update_user_id(
                temp_profile['user_id'],
                user.id,
                user.username,
                user.first_name,
                user.last_name
            )

    if chat.type == 'private':
        is_subscribed, not_subscribed = await check_user_subscription(context.bot, user.id)
        
        if not is_subscribed:
            await show_subscription_required(update, context, not_subscribed)
            return
        
        await menu.show_main_menu(update, context)


async def help_command(update: Update, context):
    help_text = (
        "📖 Бот репутации\n\n"
        "В группах: +реп / -реп (reply на сообщение)\n"
        "В ЛС: /start — меню, /help — справка\n\n"
        "Меню: профиль, топ, история, поиск, настройки"
    )
    await update.message.reply_text(help_text)


async def info_command(update: Update, context):
    try:
        if not update.message:
            return
        
        target_user = None
        db = Database()
        
        command_text = update.message.text or ""
        username_mentioned = None
        
        if update.message.entities:
            for entity in update.message.entities:
                if entity.type == "mention":
                    username_mentioned = command_text[entity.offset+1:entity.offset+entity.length].lower()
                    break
                elif entity.type == "text_mention" and entity.user:
                    target_user = entity.user
                    break
        
        if not target_user and username_mentioned:
            profile = await db.find_user_by_username(username_mentioned)
            if profile:
                from telegram import User
                target_user = User(
                    id=profile['user_id'],
                    is_bot=False,
                    first_name=profile.get('first_name', ''),
                    username=profile.get('username')
                )
        
        if not target_user:
            if update.message.reply_to_message:
                if hasattr(update.message.reply_to_message, 'forward_from') and update.message.reply_to_message.forward_from:
                    target_user = update.message.reply_to_message.forward_from
                elif hasattr(update.message.reply_to_message, 'from_user') and update.message.reply_to_message.from_user:
                    target_user = update.message.reply_to_message.from_user
        
        if not target_user:
            await update.message.reply_text(
                "❌ Ответь на сообщение юзера или укажи @username. Примеры: /и @username или /и (reply)"
            )
            return
        
        if not hasattr(target_user, 'id') or not target_user.id:
            await update.message.reply_text("❌ ID не определился.")
            return
        
        await db.get_or_create_user(
            target_user.id,
            target_user.username,
            target_user.first_name,
            target_user.last_name
        )
        
        profile = await db.get_user_profile(target_user.id)
        if not profile:
            await update.message.reply_text("❌ Нет в базе.")
            return
        
        name = profile.get('first_name') or profile.get('username') or 'Пользователь'
        username = profile.get('username')
        reputation = profile.get('reputation', 0)
        plus_reps = profile.get('plus_reps', 0)
        minus_reps = profile.get('minus_reps', 0)
        total_reps = plus_reps + minus_reps
        
        if total_reps > 0:
            plus_percent = (plus_reps / total_reps) * 100
            minus_percent = (minus_reps / total_reps) * 100
        else:
            plus_percent = 0.0
            minus_percent = 0.0
        
        text = f"👤 <b>Информация о пользователе</b>\n\n"
        
        if username:
            text += f"👤 @{username}\n\n"
        
        text += f"<blockquote>🏆 {total_reps} шт. · {plus_percent:.1f}% положительных ·\n{minus_percent:.1f}% отрицательных</blockquote>"
        
        bot_username = context.bot.username
        reviews_url = f"https://t.me/{bot_username}?start=showreviews_{username}" if username else None
        
        keyboard_buttons = []
        if reviews_url:
            keyboard_buttons.append([InlineKeyboardButton("📜 Все отзывы", url=reviews_url)])
        else:
            keyboard_buttons.append([InlineKeyboardButton("📜 Все отзывы", callback_data=f"info_history_{target_user.id}")])
        keyboard_buttons.append([InlineKeyboardButton("🛡️ Гарант", url="https://t.me/pandO_oI")])
        keyboard = InlineKeyboardMarkup(keyboard_buttons)
        
        user_photo = None
        try:
            profile_photos = await context.bot.get_user_profile_photos(user_id=target_user.id, limit=1)
            if profile_photos and profile_photos.total_count > 0:
                photo_file = profile_photos.photos[0][0]
                user_photo = photo_file.file_id
        except Exception as e:
            logger.debug(f"не загрузилось фото {target_user.id}: {e}")
        
        try:
            if user_photo:
                await update.message.reply_photo(
                    photo=user_photo,
                    caption=text,
                    reply_markup=keyboard,
                    parse_mode='HTML'
                )
            else:
                import os
                banner_path = os.path.join(os.path.dirname(__file__), "images", "ИНФО.png")
                
                if os.path.exists(banner_path):
                    with open(banner_path, 'rb') as photo:
                        await update.message.reply_photo(
                            photo=photo,
                            caption=text,
                            reply_markup=keyboard,
                            parse_mode='HTML'
                        )
                else:
                    await update.message.reply_text(text, reply_markup=keyboard, parse_mode='HTML')
        except Exception as e:
            logger.error(f"не отправилось фото: {e}", exc_info=True)
            await update.message.reply_text(text, reply_markup=keyboard, parse_mode='HTML')
    except Exception as e:
        logger.error(f"info_command: {e}", exc_info=True)
        if update.message:
            try:
                await update.message.reply_text("❌ Не вышло получить инфо.")
            except Exception:
                pass


async def init_db():
    db = Database()
    await db.init_db()
    logger.info("БД готова")


def main():
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN не задан. Добавь в .env")
        return

    async def post_init(app: Application) -> None:
        await init_db()

    application = Application.builder().token(BOT_TOKEN).post_init(post_init).build()

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("info", info_command))

    application.add_handler(CallbackQueryHandler(handle_check_subscription, pattern="^check_subscription$"))
    application.add_handler(CallbackQueryHandler(handle_info_history, pattern="^info_history_"))
    application.add_handler(CallbackQueryHandler(admin.handle_admin_callback, pattern="^admin_"))
    application.add_handler(CallbackQueryHandler(menu.handle_menu_callback))

    async def handle_cyrillic_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if update.message and update.message.text:
            text = update.message.text.strip()
            if text.lower() == "/и" or text.lower().startswith("/и ") or text.lower().startswith("/и@"):
                await info_command(update, context)
                return True
        return False
    
    application.add_handler(
        MessageHandler(
            filters.TEXT & filters.Regex(r'^/[ИиIi](\s|$|@)'),
            handle_cyrillic_info
        )
    )
    
    application.add_handler(
        MessageHandler(
            (filters.PHOTO | filters.VIDEO) & filters.ChatType.GROUPS,
            reputation.handle_reputation_text
        )
    )
    
    application.add_handler(
        MessageHandler(
            filters.TEXT & filters.ChatType.GROUPS,
            reputation.handle_reputation_text
        )
    )
    
    db = Database()
    
    async def handle_private_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not update.message:
            return
        
        user = update.effective_user
        if not user:
            return
        
        if context.user_data.get('admin_waiting_for_broadcast', False) or context.user_data.get('admin_waiting_for_button', False):
            if await db.is_admin(user.id):
                await admin.handle_admin_broadcast_message(update, context)
                return
        
        admin_flags = (
            context.user_data.get('admin_waiting_for_search', False) or
            context.user_data.get('admin_waiting_for_logs_user', False) or
            context.user_data.get('admin_waiting_for_logs_group', False) or
            context.user_data.get('admin_waiting_for_group_setting', False)
        )
        if admin_flags:
            if await db.is_admin(user.id):
                await admin.handle_admin_search_message(update, context)
                return
        
        if context.user_data.get('waiting_for_search', False):
            await menu.handle_search_message(update, context)
            return
    
    application.add_handler(
        MessageHandler(
            filters.TEXT & filters.ChatType.PRIVATE,
            handle_private_text
        )
    )
    
    async def handle_private_media(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not update.message:
            return
        
        user = update.effective_user
        if not user:
            return
        
        if context.user_data.get('admin_waiting_for_broadcast', False):
            if await db.is_admin(user.id):
                await admin.handle_admin_broadcast_message(update, context)
    
    application.add_handler(
        MessageHandler(
            (filters.PHOTO | filters.VIDEO) & filters.ChatType.PRIVATE,
            handle_private_media
        )
    )

    async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        logger.error("Exception while handling an update:", exc_info=context.error)
        if isinstance(update, Update) and update.effective_message:
            try:
                await update.effective_message.reply_text(
                    "❌ Произошла ошибка при обработке запроса. Попробуйте позже."
                )
            except Exception:
                pass

    application.add_error_handler(error_handler)

    logger.info("Бот запущен")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
