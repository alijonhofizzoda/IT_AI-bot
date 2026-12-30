"""Безопасный обзор выбранной папки: только список и чтение выбранных файлов."""
import os
from pathlib import Path

MAX_FILE_BYTES = 8000
MAX_TOTAL_BYTES = 12000
MAX_ENTRIES = 5000
SOURCE_EXTENSIONS = {'.py', '.js', '.html', '.css', '.sql'}
SKIP_DIRS = {'__pycache__', 'node_modules', 'venv', 'dist', 'build', 'vendor'}
PROTECTED = ('config', 'secret', 'credential', 'password', 'token', 'settings')


def is_link(path):
    return path.is_symlink() or getattr(path, 'is_junction', lambda: False)()


def allowed_name(path):
    return (not path.name.startswith('.') and
            path.suffix.lower() in SOURCE_EXTENSIONS and
            not any(word in path.stem.lower() for word in PROTECTED))


def inventory(root, max_bytes=MAX_FILE_BYTES):
    root = Path(root).resolve(strict=True)
    files = []
    skipped = 0
    visited = 0
    for folder, dirs, names in os.walk(root, followlinks=False):
        folder = Path(folder)
        if not folder.resolve().is_relative_to(root):
            dirs[:] = []
            skipped += 1
            continue
        for name in dirs[:]:
            path = folder / name
            if name.startswith('.') or name.lower() in SKIP_DIRS or is_link(path):
                dirs.remove(name)
                skipped += 1

        for name in names:
            visited += 1
            if visited > MAX_ENTRIES:
                return sorted(files), skipped, True
            path = folder / name
            if not allowed_name(path) or is_link(path):
                skipped += 1
                continue
            try:
                stat = path.stat()
                if (not path.is_file() or stat.st_nlink > 1 or
                        not path.resolve().is_relative_to(root) or stat.st_size > max_bytes):
                    skipped += 1
                    continue
                files.append((path.relative_to(root).as_posix(), stat.st_size))
            except OSError:
                skipped += 1
    return sorted(files), skipped, False


def read_selected(root, names, total_limit=MAX_TOTAL_BYTES):
    if not 1 <= len(names) <= 3 or len(set(names)) != len(names):
        raise ValueError('Выбери от одного до трёх разных файлов.')
    root = Path(root).resolve(strict=True)
    selected = []
    used = 0
    for name in names:
        relative = Path(name)
        if relative.is_absolute() or relative.drive or '..' in relative.parts:
            raise ValueError('Путь должен быть внутри выбранной папки.')
        if any(part.startswith('.') or part.lower() in SKIP_DIRS for part in relative.parts):
            raise ValueError('Скрытые или служебные папки недоступны.')
        original = root / relative
        if any(is_link(root.joinpath(*relative.parts[:i]))
               for i in range(1, len(relative.parts) + 1)):
            raise ValueError('Ссылки недоступны.')
        path = original.resolve(strict=True)
        if not path.is_relative_to(root) or not allowed_name(path) or not path.is_file():
            raise ValueError('Этот файл недоступен.')
        stat = path.stat()
        if stat.st_nlink > 1 or stat.st_size > MAX_FILE_BYTES:
            raise ValueError('Файл слишком большой или является жёсткой ссылкой.')
        with path.open('rb') as file:
            raw = file.read(MAX_FILE_BYTES + 1)
        if len(raw) > MAX_FILE_BYTES or used + len(raw) > total_limit:
            raise ValueError('Слишком много кода для одного запроса. Выбери меньше файлов.')
        used += len(raw)
        selected.append((relative.as_posix(), raw.decode('utf-8-sig')))
    return selected
