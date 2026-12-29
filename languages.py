languages = {}

texts = {
    'ru': {
        'start': '🤖 Добро пожаловать в IT_AI!\n💻 Выбери режим ниже 🚀',
        'help': '/dev — разработчик\n/teacher — учитель\n/start — начало',
        'dev': 'Режим Developer включён 💻',
        'teacher': 'Режим Teacher включён 📚',
        'changed': 'Язык изменён ✅'
    },
    'tg': {
        'start': '🤖 Хуш омадед ба IT_AI!\n💻 Реҷаро интихоб кунед 🚀',
        'help': '/dev — барномасоз\n/teacher — омӯзгор\n/start — оғоз',
        'dev': 'Реҷаи барномасоз фаъол шуд 💻',
        'teacher': 'Реҷаи омӯзгор фаъол шуд 📚',
        'changed': 'Забон иваз шуд ✅'
    },
    'en': {
        'start': '🤖 Welcome to IT_AI!\n💻 Choose your mode below 🚀',
        'help': '/dev — developer\n/teacher — teacher\n/start — start',
        'dev': 'Developer mode enabled 💻',
        'teacher': 'Teacher mode enabled 📚',
        'changed': 'Language changed ✅'
    }
}

def ui(user, key):
    lang = languages.get(user.id, 'auto')
    if lang == 'auto':
        lang = (user.language_code or 'ru').split('-')[0]
    return texts.get(lang, texts['ru'])[key]