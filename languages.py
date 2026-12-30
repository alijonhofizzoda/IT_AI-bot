languages = {}

texts = {
    'ru': {
        'start': (
            '🤖 IT_AI | Твой AI-наставник по программированию\n'
            '\n'
            'Учись, практикуйся и исправляй ошибки вместе со мной.\n'
            '\n'
            '💻 Developer — помощь с кодом\n'
            '👨\u200d🏫 Teacher — объяснение тем\n'
            '🐞 Ошибки и ревью — разбор твоего кода\n'
            '💡 Подсказки — решение шаг за шагом\n'
            '🎯 Задачи и мини-тесты — проверка знаний\n'
            '📈 Прогресс и сохранённое — твои результаты\n'
            '\n'
            'Выбери нужный раздел ниже 👇'
        ),
        'help': (
            '📋 Команды IT_AI\n'
            '\n'
            '/start — главное меню\n'
            '/dev — разработчик\n'
            '/teacher — учитель\n'
            '/error — разбор ошибки\n'
            '/review — проверка кода\n'
            '/hint — подсказки\n'
            '/files, /fix — файлы и исправления\n'
            '/new, /history — диалоги\n'
            '/profile — профиль\n'
            '/task, /task_ai — задачи\n'
            '/quiz, /quiz_ai — мини-тесты\n'
            '/progress — прогресс\n'
            '/saved — сохранённое\n'
            '/plan — план обучения\n'
            '/interview — собеседование\n'
            '/groups — группы курса\n'
            '/course — вопросы по материалам\n'
            '/language — язык\n'
            '/delete_data — удаление своих данных\n'
            '\n'
            '📎 Конспект: подпись /material или /course_material для группы. ZIP и фото отправляй как файлы или фотографии.'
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
            '🤖 IT_AI | Омӯзгори барномасозии ту\n'
            '\n'
            'Биё кодро омӯзем, машқ кунем ва хатоҳоро ислоҳ кунем.\n'
            '\n'
            '💻 Developer — кӯмак бо код\n'
            '👨\u200d🏫 Teacher — фаҳмонидани мавзӯъҳо\n'
            '🐞 Хатоҳо — санҷиши код\n'
            '💡 Маслиҳатҳо — қадам ба қадам\n'
            '🎯 Вазифаҳо ва тестҳо — санҷиши дониш\n'
            '📈 Пешрафт ва ҷавобҳои сабтшуда\n'
            '\n'
            'Тугмаро интихоб кун 👇'
        ),
        'help': (
            '📋 Фармонҳои IT_AI\n'
            '\n'
            '/start — менюи асосӣ\n'
            '/dev — барномасоз\n'
            '/teacher — омӯзгор\n'
            '/error — фаҳмонидани хато\n'
            '/review — санҷиши код\n'
            '/hint — маслиҳатҳо\n'
            '/files, /fix — файлҳо ва ислоҳ\n'
            '/new, /history — муколамаҳо\n'
            '/profile — профил\n'
            '/task, /task_ai — вазифаҳо\n'
            '/quiz, /quiz_ai — тестҳо\n'
            '/progress — пешрафт\n'
            '/saved — ҷавобҳои сабтшуда\n'
            '/plan — нақшаи омӯзиш\n'
            '/interview — мусоҳиба\n'
            '/groups — гурӯҳҳо\n'
            '/course — савол аз мавод\n'
            '/language — забон\n'
            '/delete_data — нест кардани маълумоти худ\n'
            '\n'
            'Маводро бо шарҳи /material ё /course_material фиристед. ZIP ва аксҳоро низ фиристодан мумкин.'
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
            '🤖 IT_AI | Your AI Programming Mentor\n'
            '\n'
            'Learn, practice and fix mistakes with me.\n'
            '\n'
            '💻 Developer — coding help\n'
            '👨\u200d🏫 Teacher — explanations\n'
            '🐞 Error and review — understand your code\n'
            '💡 Hints — step-by-step help\n'
            '🎯 Tasks and quizzes — practice your skills\n'
            '📈 Progress and saved answers\n'
            '\n'
            'Choose a section below 👇'
        ),
        'help': (
            '📋 IT_AI commands\n'
            '\n'
            '/start — main menu\n'
            '/dev — developer\n'
            '/teacher — teacher\n'
            '/error — explain errors\n'
            '/review — code review\n'
            '/hint — hints\n'
            '/files, /fix — files and fixes\n'
            '/new, /history — dialogs\n'
            '/profile — profile\n'
            '/task, /task_ai — tasks\n'
            '/quiz, /quiz_ai — quizzes\n'
            '/progress — progress\n'
            '/saved — saved answers\n'
            '/plan — study plan\n'
            '/interview — interview practice\n'
            '/groups — course groups\n'
            '/course — questions about materials\n'
            '/language — language\n'
            '/delete_data — delete your data\n'
            '\n'
            'Send notes with caption /material or /course_material for your group. ZIP projects and screenshots are supported.'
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
