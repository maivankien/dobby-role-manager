import os
import logging
import aiosqlite
import asyncio
import discord
from dotenv import load_dotenv
from datetime import datetime, timedelta, timezone
load_dotenv()

DATABASE_PATH = "sqlite/db.db"

if not os.path.exists(DATABASE_PATH):
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

logger = logging.getLogger(__name__)

_db_connection = None
_connection_lock = asyncio.Lock()


async def init_connection():
    global _db_connection
    async with _connection_lock:
        if _db_connection is None:
            _db_connection = await aiosqlite.connect(DATABASE_PATH)
            logger.info("Database connection initialized")
    return _db_connection


async def get_db_connection():
    if _db_connection is None:
        await init_connection()
    return _db_connection


async def init_database():
    db = await get_db_connection()

    await db.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT NOT NULL,
            display_name TEXT,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            total_messages INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    await db.execute('''
        CREATE TABLE IF NOT EXISTS user_topic_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            message_count INTEGER DEFAULT 0,
            last_mentioned TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id),
            UNIQUE(user_id, topic)
        )
    ''')

    await db.execute('CREATE INDEX IF NOT EXISTS idx_user_topic_stats_user_id ON user_topic_stats(user_id)')
    await db.execute('CREATE INDEX IF NOT EXISTS idx_user_topic_stats_topic ON user_topic_stats(topic)')
    await db.execute('CREATE INDEX IF NOT EXISTS idx_user_topic_stats_message_count ON user_topic_stats(message_count)')

    await db.execute('''
        CREATE TABLE IF NOT EXISTS role_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role_name TEXT NOT NULL,
            topic TEXT NOT NULL,
            guild_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
    ''')

    await db.execute('CREATE INDEX IF NOT EXISTS idx_role_history_user_id ON role_history(user_id)')
    await db.execute('CREATE INDEX IF NOT EXISTS idx_role_history_role_name ON role_history(role_name)')
    await db.execute('CREATE INDEX IF NOT EXISTS idx_role_history_topic ON role_history(topic)')
    await db.execute('CREATE INDEX IF NOT EXISTS idx_role_history_created_at ON role_history(created_at)')

    await db.commit()
    logger.info("Database tables initialized successfully")


async def upsert_user(message: discord.Message):
    user_id = message.author.id
    username = message.author.name
    display_name = message.author.display_name
    db = await get_db_connection()

    cursor = await db.execute('SELECT user_id FROM users WHERE user_id = ?', (user_id,))
    existing_user = await cursor.fetchone()

    if existing_user:
        update_fields = []
        params = []

        if username:
            update_fields.append('username = ?')
            params.append(username)

        if display_name is not None:
            update_fields.append('display_name = ?')
            params.append(display_name)

        update_fields.append('last_active = CURRENT_TIMESTAMP')
        update_fields.append('updated_at = CURRENT_TIMESTAMP')

        if update_fields:
            params.append(user_id)
            await db.execute(f'''
                UPDATE users 
                SET {', '.join(update_fields)}
                WHERE user_id = ?
            ''', params)
    else:
        await db.execute('''
            INSERT INTO users (user_id, username, display_name, last_active, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        ''', (user_id, username, display_name))

    await db.commit()


async def update_user_message_count(user_id: int):
    db = await get_db_connection()
    await db.execute('''
        UPDATE users 
        SET total_messages = total_messages + 1, 
            last_active = CURRENT_TIMESTAMP,
            updated_at = CURRENT_TIMESTAMP
        WHERE user_id = ?
    ''', (user_id,))
    await db.commit()


async def increment_topic_count(user_id: int, topic: str) -> int:
    db = await get_db_connection()

    await db.execute('''
        INSERT INTO user_topic_stats (user_id, topic, message_count, last_mentioned, updated_at)
        VALUES (?, ?, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        ON CONFLICT(user_id, topic) DO UPDATE SET 
            message_count = message_count + 1,
            last_mentioned = CURRENT_TIMESTAMP,
            updated_at = CURRENT_TIMESTAMP
    ''', (user_id, topic))

    cursor = await db.execute('''
        SELECT message_count FROM user_topic_stats WHERE user_id = ? AND topic = ?
    ''', (user_id, topic))
    row = await cursor.fetchone()
    await db.commit()

    return row[0] if row else 0


async def log_role_assignment(user_id: int, role_name: str, topic: str, guild_id: int):
    db = await get_db_connection()
    await db.execute('''
        INSERT INTO role_history (user_id, role_name, topic, guild_id)
        VALUES (?, ?, ?, ?)
    ''', (user_id, role_name, topic, guild_id))
    await db.commit()
    logger.info(
        f"Role assignment logged: user_id={user_id}, role={role_name}, topic={topic}")


def get_start_and_end_of_week(weeks_back: int = 1):
    today = datetime.now(timezone.utc)
    start_of_week = today - timedelta(days=today.weekday())
    start_of_target_week = start_of_week - timedelta(weeks=weeks_back)
    end_of_target_week = start_of_target_week + timedelta(days=7)

    start_str = start_of_target_week.strftime('%Y-%m-%d 00:00:00')
    end_str = end_of_target_week.strftime('%Y-%m-%d 00:00:00')
    return start_str, end_str


async def get_weekly_topic_stats(weeks_back: int = 1, limit: int = 5):
    start_str, end_str = get_start_and_end_of_week(weeks_back)

    db = await get_db_connection()
    query = '''
        SELECT topic, SUM(message_count) as message_count
        FROM user_topic_stats 
        WHERE last_mentioned >= ? AND last_mentioned < ?
        GROUP BY topic
        ORDER BY message_count DESC
        LIMIT ?
    '''
    
    cursor = await db.execute(query, (start_str, end_str, limit))

    return await cursor.fetchall()


async def get_weekly_role_stats(weeks_back: int = 1, limit: int = 5):
    start_str, end_str = get_start_and_end_of_week(weeks_back)

    db = await get_db_connection()
    query = '''
        SELECT rh.topic, rh.role_name, COUNT(*) as assignment_count
        FROM role_history rh
        WHERE rh.created_at >= ? AND rh.created_at < ?
        GROUP BY rh.topic, rh.role_name
        ORDER BY assignment_count DESC
        LIMIT ?
    '''
    
    cursor = await db.execute(query, (start_str, end_str, limit))
    return await cursor.fetchall()


async def get_weekly_user_activity(weeks_back: int = 1, limit: int = 5):
    start_str, end_str = get_start_and_end_of_week(weeks_back)

    db = await get_db_connection()
    cursor = await db.execute('''
        SELECT u.username, u.display_name, COUNT(DISTINCT uts.topic) as topics_count, 
               SUM(uts.message_count) as total_messages
        FROM users u
        JOIN user_topic_stats uts ON u.user_id = uts.user_id
        WHERE uts.last_mentioned >= ? AND uts.last_mentioned < ?
        GROUP BY u.user_id, u.username, u.display_name
        ORDER BY total_messages DESC
        LIMIT ?
    ''', (start_str, end_str, limit))
    return await cursor.fetchall()


async def get_weekly_summary(weeks_back: int = 1):
    topic_stats = await get_weekly_topic_stats(weeks_back)
    role_stats = await get_weekly_role_stats(weeks_back)
    user_activity = await get_weekly_user_activity(weeks_back)

    return {
        'topic_stats': topic_stats,
        'role_stats': role_stats,
        'user_activity': user_activity,
        'weeks_back': weeks_back
    }
