"""Локальный агент IT_AI: только выбранная папка и обычные Python-файлы."""
import asyncio
import difflib
import os
import tempfile
import time
from pathlib import Path

from services.code_tools import MAX_FILE_BYTES, clean_code, fix_request

PROTECTED = ('config', 'secret', 'credential', 'password', 'token', 'settings')


def resolve_target(root, relative):
    relative = Path(relative)
    if relative.is_absolute() or relative.drive or '..' in relative.parts:
        raise ValueError('Укажи относительный путь внутри выбранной папки.')
    if any(part.startswith('.') for part in relative.parts):
        raise ValueError('Скрытые файлы и папки недоступны.')
    path = (root / relative).resolve(strict=True)
    if not path.is_relative_to(root) or path.suffix.lower() != '.py' or not path.is_file():
        raise ValueError('Разрешены только Python-файлы внутри выбранной папки.')
    if any(word in path.stem.lower() for word in PROTECTED):
        raise ValueError('Файл может содержать настройки или секреты.')
    if not path.is_relative_to(root) or any(
        (root.joinpath(*relative.parts[:i])).is_symlink()
        for i in range(1, len(relative.parts) + 1)
    ):
        raise ValueError('Символические ссылки недоступны.')
    if path.stat().st_nlink > 1:
        raise ValueError('Файлы с несколькими жёсткими ссылками недоступны.')
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError('Файл больше 8 КБ.')
    return path


def preview(old, new, filename):
    return ''.join(line if line.endswith('\n') else line + '\n\\ No newline at end of file\n' for line in difflib.unified_diff(
        old.splitlines(keepends=True), new.splitlines(keepends=True),
        fromfile=filename, tofile=filename + ' (предложение)'
    ))


def apply_change(path, expected, replacement):
    if path.is_symlink() or path.read_bytes() != expected:
        raise ValueError('Файл изменился после просмотра. Повтори операцию.')
    backup = path.with_name(path.name + f'.itai-{time.time_ns()}.bak')
    with backup.open('xb') as saved:
        saved.write(expected)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            temp = Path(f.name)
            f.write(replacement)
        os.replace(temp, path)
    finally:
        if temp is not None and temp.exists():
            temp.unlink()
    return backup


async def main():
    print('IT_AI 0.2 — локальный помощник по Python')
    print('Не выбирай файлы с паролями, токенами и другими секретами.')
    root = Path(input('Разрешённая папка проекта: ')).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError('Нужна папка.')
    relative = input('Относительный путь к Python-файлу: ')
    path = resolve_target(root, relative)
    old_bytes = path.read_bytes()
    old = old_bytes.decode('utf-8-sig')
    action = input('1 — предложить исправление, 2 — восстановить копию: ').strip()

    if action == '2':
        backups = sorted(path.parent.glob(path.name + '.itai-*.bak'))
        print('Копии:')
        safe = [p for p in backups if p.is_file() and not p.is_symlink() and
                p.resolve().is_relative_to(root) and p.stat().st_size <= MAX_FILE_BYTES]
        for i, backup in enumerate(safe, start=1):
            print(i, backup.name)
        if not safe:
            print('Копий нет.')
            return
        number = int(input('Номер копии: '))
        if not 1 <= number <= len(safe):
            raise ValueError('Неверный номер.')
        replacement = safe[number - 1].read_bytes()
        new = replacement.decode('utf-8-sig')
    elif action == '1':
        from services.ai_service import ask_ai
        instruction = input('Что изменить в коде? ')
        answer = await ask_ai(fix_request(old, instruction), 'Developer', 0, remember=False)
        new = clean_code(answer)
        replacement = new.encode('utf-8')
    else:
        print('Отменено.')
        return

    if old == new:
        print('Изменений нет.')
        return
    print(preview(old, new, path.name))
    if input('Применить изменения? Напиши yes: ').strip().lower() != 'yes':
        print('Отменено. Файл не изменён.')
        return

    if resolve_target(root, relative) != path:
        raise ValueError('Путь изменился. Операция отменена.')
    backup = apply_change(path, old_bytes, replacement)
    print('Готово. Резервная копия:', backup.name)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except (ValueError, OSError, UnicodeError) as error:
        print('Ошибка:', error)
