from apps.core.models import Database as CoreDatabase

Database = CoreDatabase


class Database:
    def __init__(self):
        self.db_path = DATABASE_PATH

    async def init_db(self):
        """создаём таблицы при первом запуске"""
        async with aiosqlite.connect(self.db_path) as db:
            # users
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

            # reputation
            await db.execute('''
                CREATE TABLE IF NOT EXISTS reputation (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    from_user_id INTEGER NOT NULL,
                    to_user_id INTEGER NOT NULL,
                    value INTEGER NOT NULL,
                    group_id INTEGER,
                    comment TEXT,
                    photo_file_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (from_user_id) REFERENCES users(user_id),
                    FOREIGN KEY (to_user_id) REFERENCES users(user_id)
                )
            ''')
            
            # Добавить колонки если их нет (для существующих БД)
            try:
                await db.execute('ALTER TABLE reputation ADD COLUMN comment TEXT')
            except:
                pass
            
            try:
                await db.execute('ALTER TABLE reputation ADD COLUMN photo_file_id TEXT')
            except:
                pass
            
            try:
                await db.execute('ALTER TABLE reputation ADD COLUMN media_type TEXT DEFAULT "photo"')
            except:
                pass

            # groups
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

            # settings
            await db.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    user_id INTEGER PRIMARY KEY,
                    notifications_enabled INTEGER DEFAULT 1,
                    notification_type TEXT DEFAULT 'both',
                    language TEXT DEFAULT 'ru',
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            ''')

            # Таблица прав администраторов
            await db.execute('''
                CREATE TABLE IF NOT EXISTS admin_permissions (
                    user_id INTEGER PRIMARY KEY,
                    can_manage_users INTEGER DEFAULT 1,
                    can_manage_groups INTEGER DEFAULT 1,
                    can_view_logs INTEGER DEFAULT 1,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            ''')

            # history_logs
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

            # Индексы для оптимизации
            await db.execute('CREATE INDEX IF NOT EXISTS idx_reputation_from ON reputation(from_user_id)')
            await db.execute('CREATE INDEX IF NOT EXISTS idx_reputation_to ON reputation(to_user_id)')
            await db.execute('CREATE INDEX IF NOT EXISTS idx_reputation_created ON reputation(created_at)')
            await db.execute('CREATE INDEX IF NOT EXISTS idx_logs_user ON history_logs(user_id)')
            await db.execute('CREATE INDEX IF NOT EXISTS idx_logs_created ON history_logs(created_at)')

            await db.commit()

    async def get_or_create_user(self, user_id: int, username: Optional[str] = None,
                                 first_name: Optional[str] = None,
                                 last_name: Optional[str] = None) -> Dict:
        """найти юзера или создать"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                'SELECT * FROM users WHERE user_id = ?', (user_id,)
            ) as cursor:
                user = await cursor.fetchone()

            if not user:
                await db.execute('''
                    INSERT INTO users (user_id, username, first_name, last_name)
                    VALUES (?, ?, ?, ?)
                ''', (user_id, username, first_name, last_name))
                await db.commit()

                async with db.execute(
                    'SELECT * FROM users WHERE user_id = ?', (user_id,)
                ) as cursor:
                    user = await cursor.fetchone()

            else:
                # обновляем инфо
                await db.execute('''
                    UPDATE users 
                    SET username = ?, first_name = ?, last_name = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = ?
                ''', (username, first_name, last_name, user_id))
                await db.commit()

                async with db.execute(
                    'SELECT * FROM users WHERE user_id = ?', (user_id,)
                ) as cursor:
                    user = await cursor.fetchone()

            return dict(user)

    async def add_reputation(self, from_user_id: int, to_user_id: int, value: int,
                            group_id: Optional[int] = None, comment: Optional[str] = None,
                            photo_file_id: Optional[str] = None, media_type: str = "photo") -> bool:
        """добавить репутацию (перезаписывает если уже есть)"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверить, не забанен ли пользователь
            async with db.execute(
                'SELECT can_give_rep FROM users WHERE user_id = ?', (from_user_id,)
            ) as cursor:
                user = await cursor.fetchone()
                if not user or user[0] == 0:
                    return False

            # Проверить, есть ли уже запись от этого пользователя к этому пользователю
            # Берем последнюю запись (самую свежую)
            async with db.execute('''
                SELECT id, value FROM reputation
                WHERE from_user_id = ? AND to_user_id = ?
                ORDER BY created_at DESC
                LIMIT 1
            ''', (from_user_id, to_user_id)) as cursor:
                existing_rep = await cursor.fetchone()
            
            old_value = None
            if existing_rep:
                old_value = existing_rep[1]  # Старое значение репутации
                rep_id = existing_rep[0]
                
                # Вычисляем разницу между новым и старым значением
                diff = value - old_value
                
                # Обновляем репутацию на разницу
                await db.execute('''
                    UPDATE users 
                    SET reputation = reputation + ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = ?
                ''', (diff, to_user_id))
                
                # Обновляем счетчики plus_reps и minus_reps
                if old_value > 0 and value <= 0:
                    # Было положительное, стало отрицательное или ноль
                    await db.execute('''
                        UPDATE users 
                        SET plus_reps = plus_reps - 1,
                            minus_reps = minus_reps + CASE WHEN value < 0 THEN 1 ELSE 0 END,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE user_id = ?
                    ''', (to_user_id,))
                elif old_value < 0 and value >= 0:
                    # Было отрицательное, стало положительное или ноль
                    await db.execute('''
                        UPDATE users 
                        SET minus_reps = minus_reps - 1,
                            plus_reps = plus_reps + CASE WHEN value > 0 THEN 1 ELSE 0 END,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE user_id = ?
                    ''', (to_user_id,))
                elif old_value > 0 and value > 0:
                    # Оба положительные - счетчики не меняются
                    pass
                elif old_value < 0 and value < 0:
                    # Оба отрицательные - счетчики не меняются
                    pass
                
                # Обновляем существующую запись вместо создания новой
                await db.execute('''
                    UPDATE reputation 
                    SET value = ?, group_id = ?, comment = ?, photo_file_id = ?, media_type = ?, created_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (value, group_id, comment, photo_file_id, media_type, rep_id))
            else:
                # Если записи нет, создаем новую
                await db.execute('''
                    INSERT INTO reputation (from_user_id, to_user_id, value, group_id, comment, photo_file_id, media_type)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (from_user_id, to_user_id, value, group_id, comment, photo_file_id, media_type))
                
                # Добавляем новое значение репутации в статистику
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

            # пишем в лог
            try:
                await db.execute('''
                    INSERT INTO history_logs (user_id, action_type, target_user_id, group_id, details)
                    VALUES (?, ?, ?, ?, ?)
                ''', (from_user_id, f'rep_{"plus" if value > 0 else "minus"}', to_user_id, group_id,
                      f'Reputation {value:+d}'))
            except:
                pass  # Если таблица history_logs не существует, пропускаем

            await db.commit()
            return True

    async def check_cooldown(self, from_user_id: int, to_user_id: int,
                            cooldown_minutes: int) -> bool:
        """Проверить кулдаун между действиями"""
        async with aiosqlite.connect(self.db_path) as db:
            cutoff_time = datetime.datetime.now() - datetime.timedelta(minutes=cooldown_minutes)
            async with db.execute('''
                SELECT COUNT(*) FROM reputation
                WHERE from_user_id = ? AND to_user_id = ? AND created_at > ?
            ''', (from_user_id, to_user_id, cutoff_time)) as cursor:
                count = (await cursor.fetchone())[0]
                return count == 0

    async def check_daily_limit(self, from_user_id: int, group_id: Optional[int],
                               limit: int) -> bool:
        """Проверить дневной лимит репутаций"""
        async with aiosqlite.connect(self.db_path) as db:
            today_start = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            async with db.execute('''
                SELECT COUNT(*) FROM reputation
                WHERE from_user_id = ? AND group_id = ? AND created_at > ?
            ''', (from_user_id, group_id, today_start)) as cursor:
                count = (await cursor.fetchone())[0]
                return count < limit
    
    async def get_daily_reputation_count(self, from_user_id: int, group_id: Optional[int]) -> int:
        """Получить количество репутаций, поставленных пользователем сегодня"""
        async with aiosqlite.connect(self.db_path) as db:
            today_start = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            async with db.execute('''
                SELECT COUNT(*) FROM reputation
                WHERE from_user_id = ? AND group_id = ? AND created_at > ?
            ''', (from_user_id, group_id, today_start)) as cursor:
                count = (await cursor.fetchone())[0]
                return count or 0

    async def get_user_profile(self, user_id: int) -> Optional[Dict]:
        """Получить профиль пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('SELECT * FROM users WHERE user_id = ?', (user_id,)) as cursor:
                user = await cursor.fetchone()
                return dict(user) if user else None

    async def get_user_statistics(self, user_id: int) -> Dict:
        """Получить статистику пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row

            # Статистика полученных репутаций
            async with db.execute('''
                SELECT 
                    COUNT(*) as total_received,
                    SUM(CASE WHEN value > 0 THEN 1 ELSE 0 END) as plus_received,
                    SUM(CASE WHEN value < 0 THEN 1 ELSE 0 END) as minus_received,
                    AVG(value) as avg_reputation
                FROM reputation
                WHERE to_user_id = ?
            ''', (user_id,)) as cursor:
                received = await cursor.fetchone()

            # Статистика поставленных репутаций
            async with db.execute('''
                SELECT 
                    COUNT(*) as total_given,
                    SUM(CASE WHEN value > 0 THEN 1 ELSE 0 END) as plus_given,
                    SUM(CASE WHEN value < 0 THEN 1 ELSE 0 END) as minus_given
                FROM reputation
                WHERE from_user_id = ?
            ''', (user_id,)) as cursor:
                given = await cursor.fetchone()

            return {
                'received': dict(received) if received else {},
                'given': dict(given) if given else {}
            }

    async def get_top_users(self, limit: int = 10, offset: int = 0) -> List[Dict]:
        """Получить топ пользователей"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('''
                SELECT user_id, username, first_name, reputation, plus_reps, minus_reps
                FROM users
                ORDER BY reputation DESC
                LIMIT ? OFFSET ?
            ''', (limit, offset)) as cursor:
                users = await cursor.fetchall()
                return [dict(user) for user in users]

    async def get_reputation_history(self, user_id: Optional[int] = None,
                                     limit: int = 20, offset: int = 0) -> List[Dict]:
        """Получить историю ПОЛУЧЕННЫХ репутаций с пагинацией (только те, что ставили пользователю)"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if user_id:
                async with db.execute('''
                    SELECT r.*, 
                           u1.username as from_username, u1.first_name as from_first_name,
                           u2.username as to_username, u2.first_name as to_first_name
                    FROM reputation r
                    LEFT JOIN users u1 ON r.from_user_id = u1.user_id
                    LEFT JOIN users u2 ON r.to_user_id = u2.user_id
                    WHERE r.to_user_id = ?
                    ORDER BY r.created_at DESC
                    LIMIT ? OFFSET ?
                ''', (user_id, limit, offset)) as cursor:
                    history = await cursor.fetchall()
            else:
                async with db.execute('''
                    SELECT r.*, 
                           u1.username as from_username, u1.first_name as from_first_name,
                           u2.username as to_username, u2.first_name as to_first_name
                    FROM reputation r
                    LEFT JOIN users u1 ON r.from_user_id = u1.user_id
                    LEFT JOIN users u2 ON r.to_user_id = u2.user_id
                    ORDER BY r.created_at DESC
                    LIMIT ? OFFSET ?
                ''', (limit, offset)) as cursor:
                    history = await cursor.fetchall()

            return [dict(h) for h in history]
    
    async def get_reputation_history_count(self, user_id: Optional[int] = None) -> int:
        """Получить общее количество ПОЛУЧЕННЫХ репутаций (только те, что ставили пользователю)"""
        async with aiosqlite.connect(self.db_path) as db:
            if user_id:
                async with db.execute('''
                    SELECT COUNT(*) FROM reputation
                    WHERE to_user_id = ?
                ''', (user_id,)) as cursor:
                    count = (await cursor.fetchone())[0]
                    return count or 0
            else:
                async with db.execute('SELECT COUNT(*) FROM reputation') as cursor:
                    count = (await cursor.fetchone())[0]
                    return count or 0
    
    async def get_reputation_by_id(self, rep_id: int) -> Optional[Dict]:
        """Получить запись репутации по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('''
                SELECT r.*, 
                       u1.username as from_username, u1.first_name as from_first_name,
                       u2.username as to_username, u2.first_name as to_first_name
                FROM reputation r
                LEFT JOIN users u1 ON r.from_user_id = u1.user_id
                LEFT JOIN users u2 ON r.to_user_id = u2.user_id
                WHERE r.id = ?
            ''', (rep_id,)) as cursor:
                rep = await cursor.fetchone()
                return dict(rep) if rep else None

    async def get_or_create_group(self, group_id: int, group_title: str) -> Dict:
        """Получить или создать группу"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                'SELECT * FROM groups WHERE group_id = ?', (group_id,)
            ) as cursor:
                group = await cursor.fetchone()

            if not group:
                await db.execute('''
                    INSERT INTO groups (group_id, group_title)
                    VALUES (?, ?)
                ''', (group_id, group_title))
                await db.commit()

                async with db.execute(
                    'SELECT * FROM groups WHERE group_id = ?', (group_id,)
                ) as cursor:
                    group = await cursor.fetchone()
            else:
                await db.execute('''
                    UPDATE groups 
                    SET group_title = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE group_id = ?
                ''', (group_title, group_id))
                await db.commit()

                async with db.execute(
                    'SELECT * FROM groups WHERE group_id = ?', (group_id,)
                ) as cursor:
                    group = await cursor.fetchone()

            return dict(group)

    async def get_user_settings(self, user_id: int) -> Dict:
        """Получить настройки пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                'SELECT * FROM settings WHERE user_id = ?', (user_id,)
            ) as cursor:
                settings = await cursor.fetchone()

            if not settings:
                await db.execute('''
                    INSERT INTO settings (user_id) VALUES (?)
                ''', (user_id,))
                await db.commit()

                async with db.execute(
                    'SELECT * FROM settings WHERE user_id = ?', (user_id,)
                ) as cursor:
                    settings = await cursor.fetchone()

            return dict(settings)

    async def update_user_settings(self, user_id: int, **kwargs):
        """Обновить настройки пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            updates = []
            values = []
            for key, value in kwargs.items():
                updates.append(f'{key} = ?')
                values.append(value)

            if updates:
                values.append(user_id)
                await db.execute(f'''
                    UPDATE settings SET {', '.join(updates)} WHERE user_id = ?
                ''', values)
                await db.commit()

    async def is_admin(self, user_id: int) -> bool:
        """Проверить, является ли пользователь администратором"""
        from config import ADMIN_IDS
        if user_id in ADMIN_IDS:
            return True

        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                'SELECT COUNT(*) FROM admin_permissions WHERE user_id = ?', (user_id,)
            ) as cursor:
                count = (await cursor.fetchone())[0]
                return count > 0

    async def get_all_groups(self) -> List[Dict]:
        """Получить все группы"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('SELECT * FROM groups ORDER BY created_at DESC') as cursor:
                groups = await cursor.fetchall()
                return [dict(g) for g in groups]

    async def get_logs(self, limit: int = 100, user_id: Optional[int] = None,
                       group_id: Optional[int] = None, action_type: Optional[str] = None) -> List[Dict]:
        """Получить логи"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            query = '''
                SELECT h.*, u.username, u.first_name
                FROM history_logs h
                LEFT JOIN users u ON h.user_id = u.user_id
                WHERE 1=1
            '''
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

            async with db.execute(query, params) as cursor:
                logs = await cursor.fetchall()
                return [dict(log) for log in logs]

    async def get_bot_statistics(self) -> Dict:
        """Получить статистику бота"""
        async with aiosqlite.connect(self.db_path) as db:
            # Общая статистика
            async with db.execute('SELECT COUNT(*) FROM users WHERE user_id > 0') as cursor:
                total_users = (await cursor.fetchone())[0]

            async with db.execute('SELECT COUNT(*) FROM reputation') as cursor:
                total_reps = (await cursor.fetchone())[0]

            async with db.execute('SELECT COUNT(*) FROM groups') as cursor:
                total_groups = (await cursor.fetchone())[0]

            # Статистика репутаций
            async with db.execute('SELECT COUNT(*) FROM reputation WHERE value > 0') as cursor:
                plus_reps = (await cursor.fetchone())[0]

            async with db.execute('SELECT COUNT(*) FROM reputation WHERE value < 0') as cursor:
                minus_reps = (await cursor.fetchone())[0]

            # Статистика за сегодня
            async with db.execute('''
                SELECT COUNT(*) FROM reputation 
                WHERE DATE(created_at) = DATE('now')
            ''') as cursor:
                reps_today = (await cursor.fetchone())[0]

            # Статистика за неделю
            async with db.execute('''
                SELECT COUNT(*) FROM reputation 
                WHERE created_at >= datetime('now', '-7 days')
            ''') as cursor:
                reps_week = (await cursor.fetchone())[0]

            # Статистика за месяц
            async with db.execute('''
                SELECT COUNT(*) FROM reputation 
                WHERE created_at >= datetime('now', '-30 days')
            ''') as cursor:
                reps_month = (await cursor.fetchone())[0]

            # Топ пользователей по репутации
            async with db.execute('''
                SELECT COUNT(*) FROM users 
                WHERE reputation > 0 AND user_id > 0
            ''') as cursor:
                users_with_positive_rep = (await cursor.fetchone())[0]

            async with db.execute('''
                SELECT COUNT(*) FROM users 
                WHERE reputation < 0 AND user_id > 0
            ''') as cursor:
                users_with_negative_rep = (await cursor.fetchone())[0]

            # Средняя репутация
            async with db.execute('''
                SELECT AVG(reputation) FROM users WHERE user_id > 0
            ''') as cursor:
                avg_reputation = (await cursor.fetchone())[0] or 0

            # Активные пользователи (которые давали репутацию)
            async with db.execute('''
                SELECT COUNT(DISTINCT from_user_id) FROM reputation
            ''') as cursor:
                active_users = (await cursor.fetchone())[0]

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
        """Получить список пользователей с пагинацией"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('''
                SELECT * FROM users 
                ORDER BY created_at DESC 
                LIMIT ? OFFSET ?
            ''', (limit, offset)) as cursor:
                users = await cursor.fetchall()
                return [dict(u) for u in users]
    
    async def get_user_count(self) -> int:
        """Получить общее количество пользователей"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('SELECT COUNT(*) FROM users') as cursor:
                count = (await cursor.fetchone())[0]
                return count or 0
    
    async def get_all_users_for_broadcast(self) -> List[Dict]:
        """Получить всех пользователей для рассылки (только с реальными user_id)"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute('''
                SELECT user_id FROM users 
                WHERE user_id > 0
                ORDER BY user_id
            ''') as cursor:
                users = await cursor.fetchall()
                return [dict(u) for u in users]

    async def check_anti_spam(self, user1_id: int, user2_id: int, threshold: int) -> bool:
        """Проверить анти-накрутку (взаимные +реп)"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверить последние N взаимных +реп
            async with db.execute('''
                SELECT COUNT(*) FROM (
                    SELECT from_user_id, to_user_id FROM reputation
                    WHERE ((from_user_id = ? AND to_user_id = ?) OR 
                           (from_user_id = ? AND to_user_id = ?))
                    AND value > 0
                    ORDER BY created_at DESC
                    LIMIT ?
                )
            ''', (user1_id, user2_id, user2_id, user1_id, threshold * 2)) as cursor:
                count = (await cursor.fetchone())[0]
                if count >= threshold * 2:
                    # пишем в лог
                    await db.execute('''
                        INSERT INTO history_logs (user_id, action_type, target_user_id, details)
                        VALUES (?, ?, ?, ?)
                    ''', (user1_id, 'anti_spam_detected', user2_id,
                          f'Possible spam detected: {count} mutual +rep'))
                    await db.commit()
                return count >= threshold * 2

    async def find_user_by_username(self, username: str) -> Optional[Dict]:
        """Найти пользователя по username"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            # Убрать @ если есть
            username = username.lstrip('@')
            async with db.execute(
                'SELECT * FROM users WHERE username = ? COLLATE NOCASE', (username,)
            ) as cursor:
                user = await cursor.fetchone()
                return dict(user) if user else None
    
    async def create_user_by_username(self, username: str, first_name: Optional[str] = None) -> Dict:
        """Создать пользователя по username с временным user_id (отрицательное число)"""
        import hashlib
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            # Убрать @ если есть
            username = username.lstrip('@')
            # Создаем временный user_id на основе хеша username (отрицательное число)
            # Это позволит создать запись в БД, которая будет обновлена при первом взаимодействии
            temp_user_id = -abs(hash(username) % (10**9))  # Отрицательное число до 1 миллиарда
            
            # Проверяем, не существует ли уже пользователь с таким username
            async with db.execute(
                'SELECT * FROM users WHERE username = ? COLLATE NOCASE', (username,)
            ) as cursor:
                existing_user = await cursor.fetchone()
                if existing_user:
                    return dict(existing_user)
            
            # Создаем пользователя с временным user_id
            await db.execute('''
                INSERT INTO users (user_id, username, first_name)
                VALUES (?, ?, ?)
            ''', (temp_user_id, username, first_name or username))
            await db.commit()
            
            async with db.execute(
                'SELECT * FROM users WHERE user_id = ?', (temp_user_id,)
            ) as cursor:
                user = await cursor.fetchone()
                return dict(user) if user else None
    
    async def update_user_id(self, old_user_id: int, new_user_id: int, username: Optional[str] = None,
                             first_name: Optional[str] = None, last_name: Optional[str] = None) -> bool:
        """Обновить user_id пользователя (при первом взаимодействии)"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем, не существует ли уже пользователь с новым user_id
            async with db.execute(
                'SELECT user_id FROM users WHERE user_id = ?', (new_user_id,)
            ) as cursor:
                if await cursor.fetchone():
                    # Если пользователь с новым user_id уже существует, удаляем старую запись
                    await db.execute('DELETE FROM users WHERE user_id = ?', (old_user_id,))
                    await db.commit()
                    return True
            
            # Обновляем user_id и информацию о пользователе
            await db.execute('''
                UPDATE users 
                SET user_id = ?, username = COALESCE(?, username), 
                    first_name = COALESCE(?, first_name), 
                    last_name = COALESCE(?, last_name),
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            ''', (new_user_id, username, first_name, last_name, old_user_id))
            
            # Обновляем все связанные записи в таблице reputation
            await db.execute('''
                UPDATE reputation SET to_user_id = ? WHERE to_user_id = ?
            ''', (new_user_id, old_user_id))
            await db.execute('''
                UPDATE reputation SET from_user_id = ? WHERE from_user_id = ?
            ''', (new_user_id, old_user_id))
            
            # Обновляем связанные записи в других таблицах
            await db.execute('''
                UPDATE settings SET user_id = ? WHERE user_id = ?
            ''', (new_user_id, old_user_id))
            await db.execute('''
                UPDATE history_logs SET user_id = ? WHERE user_id = ?
            ''', (new_user_id, old_user_id))
            await db.execute('''
                UPDATE history_logs SET target_user_id = ? WHERE target_user_id = ?
            ''', (new_user_id, old_user_id))
            
            await db.commit()
            return True

