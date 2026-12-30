"""Подключение к отдельной базе PostgreSQL."""
import os
from pathlib import Path

import asyncpg
from dotenv import load_dotenv

pool = None


async def init_db():
    global pool
    load_dotenv()
    url = os.getenv('DATABASE_URL')
    if not url:
        print('DATABASE_URL не задан. История пока в памяти.')
        return False
    try:
        pool = await asyncpg.create_pool(url, min_size=1, max_size=5, timeout=5)
        schema = Path(__file__).with_name('schema.sql').read_text(encoding='utf-8')
        async with pool.acquire() as connection:
            await connection.execute(schema)
        print('PostgreSQL подключён.')
        return True
    except (asyncpg.PostgresError, OSError, TimeoutError, ValueError):
        if pool:
            await pool.close()
        pool = None
        print('PostgreSQL недоступен. История пока в памяти.')
        return False


async def close_db():
    global pool
    if pool:
        await pool.close()
        pool = None
