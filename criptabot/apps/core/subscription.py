import logging
from typing import Tuple, List
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from apps.core.config import REQUIRED_GROUPS

logger = logging.getLogger(__name__)


async def check_user_subscription(bot, user_id: int) -> Tuple[bool, List[str]]:
    if not REQUIRED_GROUPS:
        return True, []
    
    not_subscribed = []
    
    for group in REQUIRED_GROUPS:
        try:
            member = await bot.get_chat_member(chat_id=group, user_id=user_id)
            status = member.status
            
            if status in ['left', 'kicked']:
                not_subscribed.append(group)
        except Exception as e:
            logger.error(f"не проверилась подписка {group}: {e}", exc_info=True)
            not_subscribed.append(group)
    
    return len(not_subscribed) == 0, not_subscribed


def _get_group_link(group: str) -> str:
    if group.startswith('@'):
        return f"https://t.me/{group[1:]}"
    elif group.startswith(('http://', 'https://')):
        return group
    else:
        if group.startswith('-100'):
            channel_id = group[4:]
        elif group.startswith('-'):
            channel_id = group[1:]
        else:
            channel_id = group
        return f"https://t.me/c/{channel_id}"


async def _get_group_invite_link(bot, group: str) -> str:
    try:
        chat = await bot.get_chat(chat_id=group)
        if hasattr(chat, 'invite_link') and chat.invite_link:
            return chat.invite_link
    except Exception as e:
        logger.debug(f"Failed to get invite link for group {group}: {e}")
    
    return _get_group_link(group)


async def show_subscription_required(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    not_subscribed: List[str]
) -> None:
    text = (
        "Пожалуйста, подпишитесь на все\n"
        "необходимые группы, чтобы продолжить\n"
        "использование бота. После подписки - /start"
    )
    
    buttons = []
    for group in not_subscribed:
        try:
            group_link = await _get_group_invite_link(context.bot, group)
        except Exception:
            group_link = _get_group_link(group)
        
        if group_link:
            buttons.append([InlineKeyboardButton("Подписаться", url=group_link)])
    
    buttons.append([InlineKeyboardButton("✅ Проверить подписку", callback_data="check_subscription")])
    
    keyboard = InlineKeyboardMarkup(buttons)
    
    try:
        if update.message:
            await update.message.reply_text(text, reply_markup=keyboard)
        elif update.callback_query:
            await update.callback_query.answer()
            try:
                await update.callback_query.edit_message_text(text, reply_markup=keyboard)
            except Exception:
                await update.callback_query.message.reply_text(text, reply_markup=keyboard)
    except Exception as e:
        logger.error(f"не ушло сообщение подписки: {e}", exc_info=True)

