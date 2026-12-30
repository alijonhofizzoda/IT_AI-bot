"""IT_AI 0.3: локальный анализ нескольких файлов без их изменения."""
import asyncio
from pathlib import Path

from services.code_tools import syntax_error
from services.project_tools import inventory, read_selected


async def main():
    print('IT_AI 0.3 — обзор проекта (только чтение)')
    root = Path(input('Разрешённая папка проекта: ')).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError('Нужна папка.')
    files, skipped, limited = inventory(root)
    if not files:
        print('Подходящих файлов нет.')
        return

    print(f'Найдено файлов: {len(files)}. Пропущено файлов и служебных папок: {skipped}.')
    if limited:
        print('Достигнут предел просмотра папки. Выбери более узкую папку.')
    for i, (name, size) in enumerate(files[:200], 1):
        print(f'{i}. {name} — {size} байт')
    if len(files) > 200:
        print('Показаны первые 200. Для остальных выбери подпапку.')

    numbers = [int(n.strip()) for n in input('Выбери 1–3 номера через запятую: ').split(',')]
    if not numbers or any(n < 1 or n > min(len(files), 200) for n in numbers):
        raise ValueError('Неверный номер файла.')
    names = [files[n - 1][0] for n in numbers]
    print('Будут прочитаны только:', ', '.join(names))
    if input('Продолжить? yes/no: ').strip().lower() != 'yes':
        print('Отменено.')
        return

    selected = read_selected(root, names)
    for name, code in selected:
        if name.endswith('.py'):
            print(name + ': ' + (syntax_error(code) or 'синтаксических ошибок нет'))

    question = input('Что нужно выяснить о проекте? ')
    text = question + '\nАнализируй только выбранные файлы. Не утверждай, что просмотрен весь проект.'
    for name, code in selected:
        text += '\n\nФайл: ' + name + '\n' + code

    from services.ai_service import ask_ai
    answer = await ask_ai(text, 'Developer', 0, remember=False)
    print('\nОтчёт IT_AI:')
    print(answer)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except (ValueError, OSError, UnicodeError) as error:
        print('Ошибка:', error)
