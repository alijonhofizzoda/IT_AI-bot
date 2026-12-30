"""Однократная настройка отдельной учебной базы IT_AI."""
import asyncio
import getpass
import secrets
from pathlib import Path
from urllib.parse import quote

import asyncpg
from dotenv import dotenv_values, set_key


async def main():
    env = Path(__file__).with_name('.env')
    old = dotenv_values(env)
    if old.get('DATABASE_URL'):
        print('DATABASE_URL уже настроен. Ничего не меняю.')
        return

    password = getpass.getpass('Пароль PostgreSQL пользователя postgres (не токен бота): ')
    # Пароль вводится только в терминале, не записывается и не выводится.
    connection = await asyncpg.connect(
        host='127.0.0.1', port=5432, user='postgres',
        password=password, database='postgres', timeout=5
    )
    try:
        database = 'itai_db'
        role = 'itai_app'
        if await connection.fetchval('SELECT 1 FROM pg_database WHERE datname=$1', database):
            print('База itai_db уже есть. Укажи её DATABASE_URL вручную.')
            return
        if await connection.fetchval('SELECT 1 FROM pg_roles WHERE rolname=$1', role):
            print('Роль itai_app уже есть. Ничего не меняю.')
            return
        key = secrets.token_urlsafe(32)
        # Имена фиксированы, пароль генерируется Python, пользовательский текст в SQL не вставляется.
        await connection.execute("CREATE ROLE itai_app LOGIN PASSWORD '" + key + "'")
        await connection.execute('CREATE DATABASE itai_db OWNER itai_app')
        url = 'postgresql://itai_app:' + quote(key, safe='') + '@127.0.0.1:5432/itai_db'
        check = await asyncpg.connect(url, timeout=5)
        try:
            await check.execute(Path(__file__).with_name('database').joinpath('schema.sql').read_text(encoding='utf-8'))
        finally:
            await check.close()
        set_key(str(env), 'DATABASE_URL', url, quote_mode='never')
        assert dotenv_values(env).get('BOT_TOKEN') == old.get('BOT_TOKEN')
        print('Отдельная PostgreSQL база itai_db создана, DATABASE_URL сохранён в .env.')
    finally:
        await connection.close()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except (asyncpg.PostgresError, OSError, TimeoutError):
        print('Не удалось подключить PostgreSQL. Проверь пароль, порт и службу.')
