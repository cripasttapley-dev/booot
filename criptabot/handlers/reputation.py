from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.error import RetryAfter
from apps.core.models import Database
from apps.core.config import DEFAULT_REP_LIMIT_PER_DAY, DEFAULT_COOLDOWN_MINUTES, ANTI_SPAM_THRESHOLD
from apps.core.utils import safe_reply_text, safe_send_message
import re
import logging
import asyncio

db = Database()
logger = logging.getLogger(__name__)


def validate_reputation_message(text: str, has_photo: bool = False) -> tuple[bool, str]:
    text_lower = text.lower()
    
    rep_patterns = [
        r'\+[\s]*(?:реп|rep|репутация)\b',
        r'\b(?:реп|rep|репутация)[\s]*\+',
        r'-[\s]*(?:реп|rep|репутация)\b',
        r'\b(?:реп|rep|репутация)[\s]*-',
    ]
    has_rep_keyword = any(re.search(pattern, text_lower) for pattern in rep_patterns)
    
    if not has_rep_keyword:
        return False, "нет ключевого слова (+реп, +rep и т.п.)"
    
    has_username = bool(re.search(r'@\w+', text, re.IGNORECASE))
    
    if not has_username:
        return False, "укажите @username"
    
    username_match = re.search(r'@(\w+)', text, re.IGNORECASE)
    if username_match:
        username = username_match.group(1)
        comment_text = text
        for pattern in rep_patterns:
            comment_text = re.sub(pattern, '', comment_text, flags=re.IGNORECASE)
        comment_text = re.sub(r'@' + re.escape(username) + r'[+\-]', '', comment_text, flags=re.IGNORECASE)
        comment_text = re.sub(r'@' + re.escape(username) + r'\s*[+\-]', '', comment_text, flags=re.IGNORECASE)
        comment_text = re.sub(r'[+\-]\s*@' + re.escape(username), '', comment_text, flags=re.IGNORECASE)
        comment_text = re.sub(r'@' + re.escape(username) + r'\s*', '', comment_text, flags=re.IGNORECASE)
        comment_text = re.sub(r'[,\s]+', ' ', comment_text).strip()
        
        if len(comment_text) < 3:
            return False, "коммент от 3 символов"
    
    if not has_photo:
        return False, "нужен скриншот"
    
    return True, ""


async def process_single_reputation(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    command_line: str,
    photo_file_id: str,
    media_type: str,
    chat,
    user,
    group,
    is_forwarded: bool = False
):
    text = command_line.strip()
    if not text:
        return None
    
    target_user = None
    comment = None
    
    reply_msg = update.message.reply_to_message
    if reply_msg:
        if hasattr(reply_msg, 'forward_from') and reply_msg.forward_from:
            target_user = reply_msg.forward_from
        elif reply_msg.from_user:
            target_user = reply_msg.from_user
        
        if target_user:
            comment_match = re.search(r'[+\-]\s*(?:реп|rep|репутация)\s*,?\s*', text, re.IGNORECASE)
            if comment_match:
                comment = text[comment_match.end():].strip()
                if not comment:
                    comment = None
    elif '@' in text:
        username_from_text = None
        
        if update.message.entities:
            for entity in update.message.entities:
                if entity.type == "text_mention" and entity.user:
                    entity_text = (update.message.text or update.message.caption or '')[entity.offset:entity.offset+entity.length]
                    if entity_text.lower() in text.lower():
                        target_user = entity.user
                        await db.get_or_create_user(
                            target_user.id,
                            target_user.username,
                            target_user.first_name,
                            target_user.last_name
                        )
                        break
                elif entity.type == "mention":
                    entity_text = (update.message.text or update.message.caption or '')[entity.offset+1:entity.offset+entity.length].lower()
                    if entity_text in text.lower():
                        username_from_text = entity_text
        
        if not target_user:
            found_username = None
            if username_from_text:
                found_username = username_from_text
            elif update.message.entities:
                for entity in update.message.entities:
                    if entity.type == "mention":
                        entity_username = (update.message.text or update.message.caption or '')[entity.offset+1:entity.offset+entity.length].lower()
                        if entity_username in text.lower():
                            found_username = entity_username
                            break
            
            search_username = found_username
            
            if not search_username:
                username_match = re.search(r'@(\w+)', text, re.IGNORECASE)
                if username_match:
                    search_username = username_match.group(1).lower()
            
            if search_username:
                profile = await db.find_user_by_username(search_username)
                if profile:
                    from telegram import User
                    target_user = User(
                        id=profile['user_id'],
                        is_bot=False,
                        first_name=profile.get('first_name', ''),
                        username=profile.get('username')
                    )
                else:
                    try:
                        profile = await db.create_user_by_username(search_username)
                        if profile:
                            from telegram import User
                            target_user = User(
                                id=profile['user_id'],
                                is_bot=False,
                                first_name=profile.get('first_name', search_username),
                                username=profile.get('username', search_username)
                            )
                            logger.info(f"создан юзер @{search_username}")
                    except Exception as e:
                        logger.error(f"не создался @{search_username}: {e}", exc_info=True)
                
                cmd_pattern = r'(?:[+\-].*?(?:реп|rep|репутация)|(?:реп|rep|репутация).*?[+\-])'
                cmd_match = re.search(cmd_pattern, text, re.IGNORECASE)
                
                if cmd_match:
                    comment_text = text
                    username_patterns = [
                        r'@' + re.escape(search_username) + r'[+\-]',
                        r'@' + re.escape(search_username) + r'\s*[+\-]',
                        r'[+\-]\s*@' + re.escape(search_username),
                        r'@' + re.escape(search_username) + r'\s+',
                        r'@' + re.escape(search_username) + r'\s*',
                    ]
                    for pattern in username_patterns:
                        comment_text = re.sub(pattern, '', comment_text, flags=re.IGNORECASE)
                    
                    comment_text = re.sub(cmd_pattern, '', comment_text, flags=re.IGNORECASE)
                    comment_text = re.sub(r'^[,\s]+|[,\s]+$', '', comment_text)
                    comment_text = re.sub(r'\s+', ' ', comment_text).strip()
                    
                    if comment_text:
                        comment = comment_text
                    else:
                        comment = None
                else:
                    comment = None
    
    if not target_user:
        return None
    
    await db.get_or_create_user(
        target_user.id,
        target_user.username,
        target_user.first_name,
        target_user.last_name
    )
    
    if re.search(r'\+.*?(?:реп|rep|репутация)|(?:реп|rep|репутация).*?\+', text, re.IGNORECASE):
        value = 1
    elif re.search(r'-.*?(?:реп|rep|репутация)|(?:реп|rep|репутация).*?-', text, re.IGNORECASE):
        value = -1
    else:
        value = 1
    
    cooldown = group.get('cooldown_minutes', DEFAULT_COOLDOWN_MINUTES)
    if not await db.check_cooldown(user.id, target_user.id, cooldown):
        return "cooldown"
    
    if value > 0:
        if await db.check_anti_spam(user.id, target_user.id, ANTI_SPAM_THRESHOLD):
            logger.warning(f"подозрительная активность: {user.id} <-> {target_user.id}")
    
    success = await db.add_reputation(user.id, target_user.id, value, chat.id, comment, photo_file_id, media_type)
    
    if success:
        return {
            'success': True,
            'target_user': target_user,
            'value': value,
            'comment': comment
        }
    else:
        return "failed"


async def handle_reputation_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.chat:
        return

    chat = update.message.chat
    
    if hasattr(update.message, 'forward_from') and update.message.forward_from:
        user = update.message.forward_from
        is_forwarded = True
    elif hasattr(update.message, 'forward_from_chat') and update.message.forward_from_chat:
        user = update.message.from_user
        is_forwarded = False
    else:
        user = update.message.from_user
        is_forwarded = False

    if chat.type not in ['group', 'supergroup']:
        return

    await db.get_or_create_user(
        user.id,
        user.username,
        user.first_name,
        user.last_name
    )

    group = await db.get_or_create_group(chat.id, chat.title or 'Unknown')

    user_data = await db.get_user_profile(user.id)
    if user_data and user_data.get('can_give_rep') == 0:
        if is_forwarded:
            await update.message.reply_text(f"❌ Пользователь {user.first_name or user.username or 'Неизвестный'} не может ставить репутацию.")
        else:
            await update.message.reply_text("❌ Вы не можете ставить репутацию.")
        return

    full_text = update.message.text or update.message.caption or ''
    
    if not full_text and hasattr(update.message, 'forward_from') and update.message.forward_from:
        full_text = update.message.caption or ''
    
    photo_file_id = None
    media_type = "photo"

    if update.message.photo:
        photo_file_id = update.message.photo[-1].file_id
        media_type = "photo"
    elif update.message.video:
        photo_file_id = update.message.video.file_id
        media_type = "video"
    else:
        await update.message.reply_text(
            "❌ Не похоже на отзыв. Нужно: +реп/+rep, @username, коммент от 3 символов, скриншот.\n"
            "📌 Порядок не важен.",
            parse_mode='HTML'
        )
        return
    
    rep_limit = group.get('rep_limit_per_day', DEFAULT_REP_LIMIT_PER_DAY)
    
    lines = full_text.split('\n')
    command_lines = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        cmd_pattern = r'(?:[+\-].*?(?:реп|rep|репутация)|(?:реп|rep|репутация).*?[+\-])'
        
        if re.search(cmd_pattern, line, re.IGNORECASE):
            command_lines.append(line)
    
    if len(command_lines) > rep_limit:
        await update.message.reply_text(
            f"❌ Лимит {rep_limit} в день, ты хочешь {len(command_lines)}. Подожди до завтра или уменьши.",
            parse_mode='HTML'
        )
        return
    
    current_usage = await db.get_daily_reputation_count(user.id, chat.id)
    remaining = rep_limit - current_usage
    
    if len(command_lines) > remaining:
        if is_forwarded:
            await update.message.reply_text(
                f"❌ Сегодня осталось {remaining}, а хочет поставить {len(command_lines)}.",
                parse_mode='HTML'
            )
        else:
            await update.message.reply_text(
                f"❌ Сегодня осталось {remaining}, ты хочешь {len(command_lines)}.",
                parse_mode='HTML'
            )
        return
    
    valid_commands = []
    for line in command_lines:
        is_valid, error_msg = validate_reputation_message(line, has_photo=True)
        if is_valid:
            valid_commands.append(line)
        else:
            logger.debug(f"валидация не прошла: {line}, {error_msg}")
    
    if not valid_commands:
        await update.message.reply_text(
            "❌ Не похоже на отзыв. Нужно: +реп/+rep, @username, коммент от 3 символов, скриншот.\n"
            "📌 Порядок не важен.",
            parse_mode='HTML'
        )
        return
    
    results = []
    for line in valid_commands:
        result = await process_single_reputation(update, context, line, photo_file_id, media_type, chat, user, group, is_forwarded=is_forwarded)
        if result:
            results.append(result)
    
    if not results:
        await update.message.reply_text(
            "❌ Не похоже на отзыв. Нужно: +реп/+rep, @username, коммент от 3 символов, скриншот.\n"
            "📌 Порядок не важен.",
            parse_mode='HTML'
        )
        return
    
    success_count = 0
    failed_reasons = []
    messages = []
    
    for result in results:
        if result == "cooldown":
            failed_reasons.append("ранее, жди")
        elif result == "limit":
            failed_reasons.append("лимит на сегодня")
        elif result == "failed":
            failed_reasons.append("не вышло добавить")
        elif isinstance(result, dict) and result.get('success'):
            success_count += 1
            target_user = result['target_user']
            value = result['value']
            comment = result.get('comment')
            
            target_profile = await db.get_user_profile(target_user.id)
            target_reputation = target_profile.get('reputation', 0) if target_profile else 0
            
            rep_text = f"+{value}" if value > 0 else str(value)
            target_name = target_user.first_name or target_user.username or 'Пользователь'
            
            sender_name = user.first_name or user.username or 'Пользователь'
            if is_forwarded:
                msg = f"✅ <b>Репутация добавлена</b> (переслано от <a href='tg://user?id={user.id}'>{sender_name}</a>) — <a href='tg://user?id={target_user.id}'>{target_name}</a>\n"
            else:
                msg = f"✅ <b>Репутация добавлена</b> — <a href='tg://user?id={target_user.id}'>{target_name}</a>\n"
            msg += f"<blockquote>{rep_text}⭐️ | Всего: ⭐️ {target_reputation}</blockquote>"
            if comment:
                msg += f"\n<blockquote>💬 {comment}</blockquote>"
            messages.append(msg)
    
    if success_count > 0:
        final_message = "\n\n".join(messages)
        
        if failed_reasons:
            final_message += f"\n\n⚠️ Не обработано: {len(failed_reasons)}"
        
        keyboard = None
        for result in results:
            if isinstance(result, dict) and result.get('success'):
                target_user = result['target_user']
                target_username = target_user.username
                
                if target_username:
                    bot_username = context.bot.username
                    reviews_url = f"https://t.me/{bot_username}?start=showreviews_{target_username}"
                    keyboard = InlineKeyboardMarkup([
                        [InlineKeyboardButton("📜 Все отзывы", url=reviews_url)]
                    ])
                break
        
        settings = await db.get_user_settings(user.id)
        notification_type = settings.get('notification_type', 'both')
        
        if notification_type in ['group', 'both']:
            try:
                await safe_reply_text(update.message, final_message, parse_mode='HTML', reply_markup=keyboard)
            except Exception as e:
                logger.error(f"не отправилось в группу: {e}", exc_info=True)
        elif notification_type == 'private':
            try:
                await safe_send_message(
                    context.bot,
                    user.id,
                    f"📬 {final_message}",
                    parse_mode='HTML',
                    reply_markup=keyboard
                )
            except Exception as e:
                logger.error(f"не ушло в ЛС: {e}", exc_info=True)
    else:
        error_msg = "❌ Не вышло добавить репутацию.\n\n"
        if failed_reasons:
            error_msg += "Почему: " + ", ".join(failed_reasons[:5])
        try:
            await safe_reply_text(update.message, error_msg, parse_mode='HTML')
        except Exception as e:
            logger.error(f"не отправилось сообщение об ошибке: {e}", exc_info=True)


async def handle_reputation_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    if not update.message.chat or update.message.chat.type not in ['group', 'supergroup']:
        return

    text = update.message.text or update.message.caption or ''
    text = text.strip()
    
    if not text:
        return

    has_photo = bool(update.message.photo or update.message.video)
    
    lines = text.split('\n')
    has_command = False
    
    cmd_pattern = r'(?:^|\s)(?:[+\-]\s*(?:реп|rep|репутация)\b|(?:реп|rep|репутация)\s*[+\-])(?:\s|$)'
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        if re.search(cmd_pattern, line, re.IGNORECASE):
            is_valid, _ = validate_reputation_message(line, has_photo=has_photo)
            if is_valid:
                has_command = True
                break
    
    if has_command:
        if has_photo:
            await handle_reputation_command(update, context)
        else:
            user_id = update.message.from_user.id
            chat_id = update.message.chat.id
            key = f"waiting_photo_{chat_id}_{user_id}"
            context.user_data[key] = {
                'text': text,
                'message_id': update.message.message_id,
                'timestamp': update.message.date.timestamp() if update.message.date else 0
            }
            try:
                await safe_reply_text(
                    update.message,
                    "📷 Скинь скрин следом — отзыв оформится.",
                    parse_mode='HTML'
                )
            except Exception as e:
                logger.error(f"не отправилось сообщение ожидания фото: {e}", exc_info=True)
    elif has_photo:
        user_id = update.message.from_user.id
        chat_id = update.message.chat.id
        key = f"waiting_photo_{chat_id}_{user_id}"
        waiting_data = context.user_data.get(key)
        
        if waiting_data:
            import time
            current_time = update.message.date.timestamp() if update.message.date else time.time()
            if current_time - waiting_data.get('timestamp', 0) < 300:
                saved_text = waiting_data.get('text', '')
                saved_lines = saved_text.split('\n')
                has_saved_command = False
                cmd_pattern = r'(?:^|\s)(?:[+\-]\s*(?:реп|rep|репутация)\b|(?:реп|rep|репутация)\s*[+\-])(?:\s|$)'
                
                for line in saved_lines:
                    line = line.strip()
                    if not line:
                        continue
                    if re.search(cmd_pattern, line, re.IGNORECASE):
                        is_valid, _ = validate_reputation_message(line, has_photo=True)
                        if is_valid:
                            has_saved_command = True
                            break
                
                if has_saved_command:
                    photo_file_id = None
                    media_type = "photo"
                    if update.message.photo:
                        photo_file_id = update.message.photo[-1].file_id
                        media_type = "photo"
                    elif update.message.video:
                        photo_file_id = update.message.video.file_id
                        media_type = "video"
                    
                    if photo_file_id:
                        update.message.caption = waiting_data['text']
                        update.message.text = waiting_data['text']
                        
                        context.user_data.pop(key, None)
                        await handle_reputation_command(update, context)
                else:
                    context.user_data.pop(key, None)
            else:
                context.user_data.pop(key, None)

