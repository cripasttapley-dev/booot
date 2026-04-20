import aiosqlite
import datetime
import logging
from typing import Optional, List, Dict
from pathlib import Path
from apps.core.config import DATABASE_PATH

logger = logging.getLogger(__name__)


class Database:
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DATABASE_PATH

    async def _execute(self, query: str, params: tuple = ()):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(query, params)
            await db.commit()

    async def _fetch_one(self, query: str, params: tuple = ()) -> Optional[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(query, params) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def _fetch_all(self, query: str, params: tuple = ()) -> List[Dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def init_db(self):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    reputation INTEGER DEFAULT 0,
                    plus_reps INTEGER DEFAULT 0,
                    minus_reps INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_banned INTEGER DEFAULT 0,
                    can_give_rep INTEGER DEFAULT 1
                )
            ''')

            await db.execute('''
                CREATE TABLE IF NOT EXISTS reputation (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    from_user_id INTEGER NOT NULL,
                    to_user_id INTEGER NOT NULL,
                    value INTEGER NOT NULL,
                    group_id INTEGER,
                    comment TEXT,
                    photo_file_id TEXT,
                    media_type TEXT DEFAULT "photo",
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (from_user_id) REFERENCES users(user_id),
                    FOREIGN KEY (to_user_id) REFERENCES users(user_id)
                )
            ''')

            await db.execute('''
                CREATE TABLE IF NOT EXISTS groups (
                    group_id INTEGER PRIMARY KEY,
                    group_title TEXT,
                    rep_limit_per_day INTEGER DEFAULT 10,
                    cooldown_minutes INTEGER DEFAULT 5,
                    notifications_enabled INTEGER DEFAULT 1,
                    notification_type TEXT DEFAULT 'both',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            await db.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    user_id INTEGER PRIMARY KEY,
                    notifications_enabled INTEGER DEFAULT 1,
                    notification_type TEXT DEFAULT 'both',
                    language TEXT DEFAULT 'ru',
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            ''')

            await db.execute('''
                CREATE TABLE IF NOT EXISTS admin_permissions (
                    user_id INTEGER PRIMARY KEY,
                    can_manage_users INTEGER DEFAULT 1,
                    can_manage_groups INTEGER DEFAULT 1,
                    can_view_logs INTEGER DEFAULT 1,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            ''')

            await db.execute('''
                CREATE TABLE IF NOT EXISTS history_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    action_type TEXT,
                    target_user_id INTEGER,
                    group_id INTEGER,
                    details TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            ''')

            await db.execute('CREATE INDEX IF NOT EXISTS idx_reputation_from ON reputation(from_user_id)')
            await db.execute('CREATE INDEX IF NOT EXISTS idx_reputation_to ON reputation(to_user_id)')
            await db.execute('CREATE INDEX IF NOT EXISTS idx_reputation_created ON reputation(created_at)')
            await db.execute('CREATE INDEX IF NOT EXISTS idx_logs_user ON history_logs(user_id)')
            await db.execute('CREATE INDEX IF NOT EXISTS idx_logs_created ON history_logs(created_at)')

            for column in ['comment', 'photo_file_id', 'media_type']:
                try:
                    await db.execute(f'ALTER TABLE reputation ADD COLUMN {column} TEXT')
                except aiosqlite.OperationalError:
                    pass

            await db.commit()

    async def get_or_create_user(
        self,
        user_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None
    ) -> Dict:
        user = await self._fetch_one('SELECT * FROM users WHERE user_id = ?', (user_id,))
        
        if not user:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    'INSERT INTO users (user_id, username, first_name, last_name) VALUES (?, ?, ?, ?)',
                    (user_id, username, first_name, last_name)
                )
                await db.commit()
            user = await self._fetch_one('SELECT * FROM users WHERE user_id = ?', (user_id,))
        else:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    'UPDATE users SET username = ?, first_name = ?, last_name = ?, updated_at = CURRENT_TIMESTAMP WHERE user_id = ?',
                    (username, first_name, last_name, user_id)
                )
                await db.commit()
            user = await self._fetch_one('SELECT * FROM users WHERE user_id = ?', (user_id,))
        
        return user

    async def get_user_profile(self, user_id: int) -> Optional[Dict]:
        return await self._fetch_one('SELECT * FROM users WHERE user_id = ?', (user_id,))

    async def is_admin(self, user_id: int) -> bool:
        from apps.core.config import ADMIN_IDS
        if user_id in ADMIN_IDS:
            return True
        result = await self._fetch_one('SELECT COUNT(*) as count FROM admin_permissions WHERE user_id = ?', (user_id,))
        return result and result.get('count', 0) > 0

    async def find_user_by_username(self, username: str) -> Optional[Dict]:
        username = username.lstrip('@')
        return await self._fetch_one('SELECT * FROM users WHERE username = ? COLLATE NOCASE', (username,))

    async def create_user_by_username(self, username: str, first_name: Optional[str] = None) -> Dict:
        username = username.lstrip('@')
        temp_user_id = -abs(hash(username) % (10**9))
        
        existing = await self.find_user_by_username(username)
        if existing:
            return existing
        
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                'INSERT INTO users (user_id, username, first_name) VALUES (?, ?, ?)',
                (temp_user_id, username, first_name or username)
            )
            await db.commit()
        
        return await self._fetch_one('SELECT * FROM users WHERE user_id = ?', (temp_user_id,))

    async def update_user_id(
        self,
        old_user_id: int,
        new_user_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None
    ) -> bool:
        async with aiosqlite.connect(self.db_path) as db:
            existing = await self._fetch_one('SELECT user_id FROM users WHERE user_id = ?', (new_user_id,))
            if existing:
                await db.execute('DELETE FROM users WHERE user_id = ?', (old_user_id,))
                await db.commit()
                return True
            
            await db.execute('''
                UPDATE users 
                SET user_id = ?, username = COALESCE(?, username), 
                    first_name = COALESCE(?, first_name), 
                    last_name = COALESCE(?, last_name),
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            ''', (new_user_id, username, first_name, last_name, old_user_id))
            
            await db.execute('UPDATE reputation SET to_user_id = ? WHERE to_user_id = ?', (new_user_id, old_user_id))
            await db.execute('UPDATE reputation SET from_user_id = ? WHERE from_user_id = ?', (new_user_id, old_user_id))
            await db.execute('UPDATE settings SET user_id = ? WHERE user_id = ?', (new_user_id, old_user_id))
            await db.execute('UPDATE history_logs SET user_id = ? WHERE user_id = ?', (new_user_id, old_user_id))
            await db.execute('UPDATE history_logs SET target_user_id = ? WHERE target_user_id = ?', (new_user_id, old_user_id))
            
            await db.commit()
        return True

    async def add_reputation(
        self,
        from_user_id: int,
        to_user_id: int,
        value: int,
        group_id: Optional[int] = None,
        comment: Optional[str] = None,
        photo_file_id: Optional[str] = None,
        media_type: str = "photo"
    ) -> bool:
        async with aiosqlite.connect(self.db_path) as db:
            user = await self._fetch_one('SELECT can_give_rep FROM users WHERE user_id = ?', (from_user_id,))
            if not user or user.get('can_give_rep', 0) == 0:
                return False

            existing_rep = await self._fetch_one('''
                SELECT id, value FROM reputation
                WHERE from_user_id = ? AND to_user_id = ?
                ORDER BY created_at DESC
                LIMIT 1
            ''', (from_user_id, to_user_id))
            
            old_value = None
            if existing_rep:
                old_value = existing_rep.get('value')
                rep_id = existing_rep.get('id')
                diff = value - old_value
                
                await db.execute('''
                    UPDATE users 
                    SET reputation = reputation + ?, updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = ?
                ''', (diff, to_user_id))
                
                if old_value > 0 and value <= 0:
                    await db.execute('''
                        UPDATE users 
                        SET plus_reps = plus_reps - 1,
                            minus_reps = minus_reps + CASE WHEN value < 0 THEN 1 ELSE 0 END,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE user_id = ?
                    ''', (to_user_id,))
                elif old_value < 0 and value >= 0:
                    await db.execute('''
                        UPDATE users 
                        SET minus_reps = minus_reps - 1,
                            plus_reps = plus_reps + CASE WHEN value > 0 THEN 1 ELSE 0 END,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE user_id = ?
                    ''', (to_user_id,))
                
                await db.execute('''
                    UPDATE reputation 
                    SET value = ?, group_id = ?, comment = ?, photo_file_id = ?, media_type = ?, created_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (value, group_id, comment, photo_file_id, media_type, rep_id))
            else:
                await db.execute('''
                    INSERT INTO reputation (from_user_id, to_user_id, value, group_id, comment, photo_file_id, media_type)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (from_user_id, to_user_id, value, group_id, comment, photo_file_id, media_type))
                
                if value > 0:
                    await db.execute('''
                        UPDATE users 
                        SET reputation = reputation + ?, plus_reps = plus_reps + 1,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE user_id = ?
                    ''', (value, to_user_id))
                elif value < 0:
                    await db.execute('''
                        UPDATE users 
                        SET reputation = reputation + ?, minus_reps = minus_reps + 1,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE user_id = ?
                    ''', (value, to_user_id))

            try:
                await db.execute('''
                    INSERT INTO history_logs (user_id, action_type, target_user_id, group_id, details)
                    VALUES (?, ?, ?, ?, ?)
                ''', (from_user_id, f'rep_{"plus" if value > 0 else "minus"}', to_user_id, group_id, f'Reputation {value:+d}'))
            except Exception:
                pass

            await db.commit()
            return True

    async def check_cooldown(self, from_user_id: int, to_user_id: int, cooldown_minutes: int) -> bool:
        cutoff_time = datetime.datetime.now() - datetime.timedelta(minutes=cooldown_minutes)
        result = await self._fetch_one('''
            SELECT COUNT(*) as count FROM reputation
            WHERE from_user_id = ? AND to_user_id = ? AND created_at > ?
        ''', (from_user_id, to_user_id, cutoff_time))
        return result and result.get('count', 0) == 0

    async def check_daily_limit(self, from_user_id: int, group_id: Optional[int], limit: int) -> bool:
        today_start = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        result = await self._fetch_one('''
            SELECT COUNT(*) as count FROM reputation
            WHERE from_user_id = ? AND group_id = ? AND created_at > ?
        ''', (from_user_id, group_id, today_start))
        return result and result.get('count', 0) < limit

    async def get_daily_reputation_count(self, from_user_id: int, group_id: Optional[int]) -> int:
        today_start = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        result = await self._fetch_one('''
            SELECT COUNT(*) as count FROM reputation
            WHERE from_user_id = ? AND group_id = ? AND created_at > ?
        ''', (from_user_id, group_id, today_start))
        return result.get('count', 0) if result else 0

    async def get_user_statistics(self, user_id: int) -> Dict:
        received = await self._fetch_one('''
            SELECT 
                COUNT(*) as total_received,
                SUM(CASE WHEN value > 0 THEN 1 ELSE 0 END) as plus_received,
                SUM(CASE WHEN value < 0 THEN 1 ELSE 0 END) as minus_received,
                AVG(value) as avg_reputation
            FROM reputation
            WHERE to_user_id = ?
        ''', (user_id,))

        given = await self._fetch_one('''
            SELECT 
                COUNT(*) as total_given,
                SUM(CASE WHEN value > 0 THEN 1 ELSE 0 END) as plus_given,
                SUM(CASE WHEN value < 0 THEN 1 ELSE 0 END) as minus_given
            FROM reputation
            WHERE from_user_id = ?
        ''', (user_id,))

        return {
            'received': received or {},
            'given': given or {}
        }

    async def get_top_users(self, limit: int = 10, offset: int = 0) -> List[Dict]:
        return await self._fetch_all('''
            SELECT user_id, username, first_name, reputation, plus_reps, minus_reps
            FROM users
            ORDER BY reputation DESC
            LIMIT ? OFFSET ?
        ''', (limit, offset))

    async def get_reputation_history(
        self,
        user_id: Optional[int] = None,
        limit: int = 20,
        offset: int = 0
    ) -> List[Dict]:
        if user_id:
            return await self._fetch_all('''
                SELECT r.*, 
                       u1.username as from_username, u1.first_name as from_first_name,
                       u2.username as to_username, u2.first_name as to_first_name
                FROM reputation r
                LEFT JOIN users u1 ON r.from_user_id = u1.user_id
                LEFT JOIN users u2 ON r.to_user_id = u2.user_id
                WHERE r.to_user_id = ?
                ORDER BY r.created_at DESC
                LIMIT ? OFFSET ?
            ''', (user_id, limit, offset))
        else:
            return await self._fetch_all('''
                SELECT r.*, 
                       u1.username as from_username, u1.first_name as from_first_name,
                       u2.username as to_username, u2.first_name as to_first_name
                FROM reputation r
                LEFT JOIN users u1 ON r.from_user_id = u1.user_id
                LEFT JOIN users u2 ON r.to_user_id = u2.user_id
                ORDER BY r.created_at DESC
                LIMIT ? OFFSET ?
            ''', (limit, offset))

    async def get_reputation_history_count(self, user_id: Optional[int] = None) -> int:
        if user_id:
            result = await self._fetch_one('SELECT COUNT(*) as count FROM reputation WHERE to_user_id = ?', (user_id,))
        else:
            result = await self._fetch_one('SELECT COUNT(*) as count FROM reputation')
        return result.get('count', 0) if result else 0

    async def get_reputation_by_id(self, rep_id: int) -> Optional[Dict]:
        return await self._fetch_one('''
            SELECT r.*, 
                   u1.username as from_username, u1.first_name as from_first_name,
                   u2.username as to_username, u2.first_name as to_first_name
            FROM reputation r
            LEFT JOIN users u1 ON r.from_user_id = u1.user_id
            LEFT JOIN users u2 ON r.to_user_id = u2.user_id
            WHERE r.id = ?
        ''', (rep_id,))

    async def get_or_create_group(self, group_id: int, group_title: str) -> Dict:
        group = await self._fetch_one('SELECT * FROM groups WHERE group_id = ?', (group_id,))

        if not group:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('INSERT INTO groups (group_id, group_title) VALUES (?, ?)', (group_id, group_title))
                await db.commit()
            group = await self._fetch_one('SELECT * FROM groups WHERE group_id = ?', (group_id,))
        else:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('UPDATE groups SET group_title = ?, updated_at = CURRENT_TIMESTAMP WHERE group_id = ?', (group_title, group_id))
                await db.commit()
            group = await self._fetch_one('SELECT * FROM groups WHERE group_id = ?', (group_id,))

        return group

    async def get_user_settings(self, user_id: int) -> Dict:
        settings = await self._fetch_one('SELECT * FROM settings WHERE user_id = ?', (user_id,))

        if not settings:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute('INSERT INTO settings (user_id) VALUES (?)', (user_id,))
                await db.commit()
            settings = await self._fetch_one('SELECT * FROM settings WHERE user_id = ?', (user_id,))

        return settings

    async def update_user_settings(self, user_id: int, **kwargs):
        if not kwargs:
            return
        
        updates = [f'{key} = ?' for key in kwargs.keys()]
        values = list(kwargs.values()) + [user_id]
        
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(f'UPDATE settings SET {", ".join(updates)} WHERE user_id = ?', values)
            await db.commit()

    async def get_all_groups(self) -> List[Dict]:
        return await self._fetch_all('SELECT * FROM groups ORDER BY created_at DESC')

    async def get_logs(
        self,
        limit: int = 100,
        user_id: Optional[int] = None,
        group_id: Optional[int] = None,
        action_type: Optional[str] = None
    ) -> List[Dict]:
        query = 'SELECT h.*, u.username, u.first_name FROM history_logs h LEFT JOIN users u ON h.user_id = u.user_id WHERE 1=1'
        params = []

        if user_id:
            query += ' AND h.user_id = ?'
            params.append(user_id)

        if group_id:
            query += ' AND h.group_id = ?'
            params.append(group_id)

        if action_type:
            query += ' AND h.action_type = ?'
            params.append(action_type)

        query += ' ORDER BY h.created_at DESC LIMIT ?'
        params.append(limit)

        return await self._fetch_all(query, tuple(params))

    async def get_bot_statistics(self) -> Dict:
        total_users = (await self._fetch_one('SELECT COUNT(*) as count FROM users WHERE user_id > 0')).get('count', 0)
        total_reps = (await self._fetch_one('SELECT COUNT(*) as count FROM reputation')).get('count', 0)
        total_groups = (await self._fetch_one('SELECT COUNT(*) as count FROM groups')).get('count', 0)
        plus_reps = (await self._fetch_one('SELECT COUNT(*) as count FROM reputation WHERE value > 0')).get('count', 0)
        minus_reps = (await self._fetch_one('SELECT COUNT(*) as count FROM reputation WHERE value < 0')).get('count', 0)
        reps_today = (await self._fetch_one("SELECT COUNT(*) as count FROM reputation WHERE DATE(created_at) = DATE('now')")).get('count', 0)
        reps_week = (await self._fetch_one("SELECT COUNT(*) as count FROM reputation WHERE created_at >= datetime('now', '-7 days')")).get('count', 0)
        reps_month = (await self._fetch_one("SELECT COUNT(*) as count FROM reputation WHERE created_at >= datetime('now', '-30 days')")).get('count', 0)
        users_with_positive_rep = (await self._fetch_one('SELECT COUNT(*) as count FROM users WHERE reputation > 0 AND user_id > 0')).get('count', 0)
        users_with_negative_rep = (await self._fetch_one('SELECT COUNT(*) as count FROM users WHERE reputation < 0 AND user_id > 0')).get('count', 0)
        avg_reputation = (await self._fetch_one('SELECT AVG(reputation) as avg FROM users WHERE user_id > 0')).get('avg', 0) or 0
        active_users = (await self._fetch_one('SELECT COUNT(DISTINCT from_user_id) as count FROM reputation')).get('count', 0)

        return {
            'total_users': total_users,
            'total_reputations': total_reps,
            'total_groups': total_groups,
            'plus_reps': plus_reps,
            'minus_reps': minus_reps,
            'reps_today': reps_today,
            'reps_week': reps_week,
            'reps_month': reps_month,
            'users_with_positive_rep': users_with_positive_rep,
            'users_with_negative_rep': users_with_negative_rep,
            'avg_reputation': round(avg_reputation, 2) if avg_reputation else 0,
            'active_users': active_users
        }

    async def get_all_users(self, limit: int = 20, offset: int = 0) -> List[Dict]:
        return await self._fetch_all('SELECT * FROM users ORDER BY created_at DESC LIMIT ? OFFSET ?', (limit, offset))

    async def get_user_count(self) -> int:
        result = await self._fetch_one('SELECT COUNT(*) as count FROM users')
        return result.get('count', 0) if result else 0

    async def get_all_users_for_broadcast(self) -> List[Dict]:
        return await self._fetch_all('SELECT user_id FROM users WHERE user_id > 0 ORDER BY user_id')

    async def check_anti_spam(self, user1_id: int, user2_id: int, threshold: int) -> bool:
        result = await self._fetch_one('''
            SELECT COUNT(*) as count FROM (
                SELECT from_user_id, to_user_id FROM reputation
                WHERE ((from_user_id = ? AND to_user_id = ?) OR 
                       (from_user_id = ? AND to_user_id = ?))
                AND value > 0
                ORDER BY created_at DESC
                LIMIT ?
            )
        ''', (user1_id, user2_id, user2_id, user1_id, threshold * 2))
        
        count = result.get('count', 0) if result else 0
        if count >= threshold * 2:
            try:
                await self._execute('''
                    INSERT INTO history_logs (user_id, action_type, target_user_id, details)
                    VALUES (?, ?, ?, ?)
                ''', (user1_id, 'anti_spam_detected', user2_id, f'Possible spam detected: {count} mutual +rep'))
            except Exception:
                pass
        
        return count >= threshold * 2
