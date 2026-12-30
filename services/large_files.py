"""Один небольшой фрагмент большого файла за запрос."""
MAX_TELEGRAM_BYTES = 20_000_000
PART_CHARS = 2000


def select_part(code, number, size=PART_CHARS):
    total = max(1, (len(code) + size - 1) // size)
    if number < 1 or number > total:
        raise ValueError(f'Выбери часть от 1 до {total}.')
    start = (number - 1) * size
    return code[start:start + size], total


def part_request(caption):
    parts = (caption or '').strip().split(maxsplit=2)
    if not parts or parts[0] != '/part':
        return 1, caption or 'Объясни этот фрагмент кода.'
    if len(parts) < 2 or not parts[1].isdigit():
        raise ValueError('Укажи номер, например /part 2.')
    question = parts[2] if len(parts) == 3 else 'Объясни этот фрагмент кода.'
    return int(parts[1]), question
