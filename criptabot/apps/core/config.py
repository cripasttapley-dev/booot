import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

BOT_TOKEN = os.getenv('BOT_TOKEN', '8724219867:AAG8qlez2VmhtbPz52R8wgMzhb1wfyXAWqQ')

ADMIN_IDS = [6414787907, 8112856572, 8309950034, 8188688038, 954782345, 8117329356, 6755723968]

DEFAULT_REP_LIMIT_PER_DAY = 10
DEFAULT_COOLDOWN_MINUTES = 15
ANTI_SPAM_THRESHOLD = 5

DATABASE_PATH = BASE_DIR / 'reputation_bot.db'

REQUIRED_GROUPS = [
    '@verifhaab',
    '@criptoveriv'
]

NOTIFICATION_TYPES = {
    'silent': 'Тишина',
    'private': 'Только в ЛС',
    'group': 'Только в группе',
    'both': 'Везде'
}

