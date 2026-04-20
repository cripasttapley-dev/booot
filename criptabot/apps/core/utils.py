import asyncio
import logging
from telegram.error import RetryAfter

logger = logging.getLogger(__name__)


async def safe_reply_text(message, text, max_retries=3, **kwargs):
    for attempt in range(max_retries):
        try:
            return await message.reply_text(text, **kwargs)
        except RetryAfter as e:
            if attempt < max_retries - 1:
                wait_time = e.retry_after + 1
                logger.warning(f"flood, жду {wait_time}с")
                await asyncio.sleep(wait_time)
            else:
                logger.error(f"Failed to send message after {max_retries} attempts: {e}")
                raise
        except Exception as e:
            logger.error(f"не отправилось: {e}", exc_info=True)
            raise


async def safe_send_message(bot, chat_id, text, max_retries=3, **kwargs):
    for attempt in range(max_retries):
        try:
            return await bot.send_message(chat_id=chat_id, text=text, **kwargs)
        except RetryAfter as e:
            if attempt < max_retries - 1:
                wait_time = e.retry_after + 1
                logger.warning(f"flood, жду {wait_time}с")
                await asyncio.sleep(wait_time)
            else:
                logger.error(f"Failed to send message after {max_retries} attempts: {e}")
                raise
        except Exception as e:
            logger.error(f"не отправилось: {e}", exc_info=True)
            raise

