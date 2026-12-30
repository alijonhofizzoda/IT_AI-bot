languages = {}

texts = {
    'ru': {
        'start': (
            '🤖 Добро пожаловать в IT_AI 0.3!\n\n'
            '💻 /dev — помощь с кодом\n'
            '📚 /teacher — обучение\n'
            '📎 /files — анализ файлов\n'
            '🛠 /fix — исправление Python-файла\n\n'
            'Выбери кнопку ниже или просто напиши вопрос.'
        ),
        'help': (
            '📋 Команды IT_AI\n\n'
            '/start — главное меню\n/dev — разработчик\n'
            '/teacher — учитель\n/files — как отправить код\n'
            '/fix — как получить исправленный файл\n'
            '/language — выбор языка'
        ),
        'files': (
            '📎 Анализ файла\n'
            '\n'
            'Отправь .py, .js, .html, .css или .sql как документ до 20 МБ.\n'
            'До 8 КБ анализируется весь файл. Для большого файла — только выбранная часть.\n'
            'Для второй части напиши /part 2 в подписи.\n'
            'Не отправляй пароли, токены или .env.'
        ),
        'fix': (
            '🛠 Исправление Python\n\n'
            '1. Прикрепи файл .py (до 8 КБ).\n'
            '2. В подписи к файлу напиши /fix.\n'
            '3. Получи отдельный исправленный файл.\n\n'
            'Оригинал не меняется. Проверь логику перед запуском.'
        ),
        'dev': 'Режим Developer включён 💻',
        'teacher': 'Режим Teacher включён 📚',
        'changed': 'Язык изменён ✅'
    },
    'tg': {
        'start': (
            '🤖 Хуш омадед ба IT_AI 0.3!\n\n'
            '💻 /dev — кӯмак бо код\n'
            '📚 /teacher — омӯзиши барномасозӣ\n'
            '📎 /files — таҳлили файлҳо\n'
            '🛠 /fix — ислоҳи файли Python\n\n'
            'Тугмаро интихоб кунед ё савол диҳед.'
        ),
        'help': (
            '📋 Фармонҳои IT_AI\n\n'
            '/start — менюи асосӣ\n/dev — барномасоз\n'
            '/teacher — омӯзгор\n/files — фиристодани код\n'
            '/fix — гирифтани файли ислоҳшуда\n'
            '/language — интихоби забон'
        ),
        'files': (
            '📎 Таҳлили файл\n'
            '\n'
            'Файли .py, .js, .html, .css ё .sql то 20 МБ фиристед.\n'
            'То 8 КБ тамоми файл, барои файли калон танҳо қисми интихобшуда таҳлил мешавад.\n'
            'Барои қисми дуюм дар шарҳи файл /part 2 нависед.\n'
            'Парол, токен ё .env нафиристед.'
        ),
        'fix': (
            '🛠 Ислоҳи Python\n\n'
            '1. Файли .py (то 8 КБ) фиристед.\n'
            '2. Дар шарҳи файл /fix нависед.\n'
            '3. Файли алоҳидаи ислоҳшударо гиред.\n\n'
            'Файли аслӣ тағйир намеёбад. Пеш аз иҷро кодро санҷед.'
        ),
        'dev': 'Реҷаи барномасоз фаъол шуд 💻',
        'teacher': 'Реҷаи омӯзгор фаъол шуд 📚',
        'changed': 'Забон иваз шуд ✅'
    },
    'en': {
        'start': (
            '🤖 Welcome to IT_AI 0.3!\n\n'
            '💻 /dev — coding help\n'
            '📚 /teacher — learn programming\n'
            '📎 /files — analyze code files\n'
            '🛠 /fix — fix a Python file\n\n'
            'Choose a button below or ask a question.'
        ),
        'help': (
            '📋 IT_AI commands\n\n'
            '/start — main menu\n/dev — developer\n'
            '/teacher — teacher\n/files — how to upload code\n'
            '/fix — how to get a corrected file\n'
            '/language — select a language'
        ),
        'files': (
            '📎 Code analysis\n'
            '\n'
            'Upload .py, .js, .html, .css or .sql up to 20 MB.\n'
            'Files up to 8 KB are analyzed fully. For larger files, only the selected part is analyzed.\n'
            'Use /part 2 in the caption for the second part.\n'
            'Do not send passwords, tokens or .env files.'
        ),
        'fix': (
            '🛠 Fix Python\n\n'
            '1. Attach a .py file (up to 8 KB).\n'
            '2. Add /fix as the file caption.\n'
            '3. Receive a separate corrected file.\n\n'
            'The original is unchanged. Review the logic before running.'
        ),
        'dev': 'Developer mode enabled 💻',
        'teacher': 'Teacher mode enabled 📚',
        'changed': 'Language changed ✅'
    }
}


def ui(user, key):
    lang = languages.get(user.id, 'auto')
    if lang == 'auto':
        lang = (user.language_code or 'ru').split('-')[0]
    if lang not in texts:
        lang = 'ru'
    return texts[lang][key]
