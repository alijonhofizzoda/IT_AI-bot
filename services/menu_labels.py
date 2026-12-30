from languages import languages

LABELS = {
  "dev": [
    "💻 Developer",
    "💻 Developer",
    "💻 Developer"
  ],
  "teacher": [
    "👨‍🏫 Teacher",
    "👨‍🏫 Teacher",
    "👨‍🏫 Teacher"
  ],
  "error": [
    "🐞 Моя ошибка",
    "🐞 Хатои ман",
    "🐞 My error"
  ],
  "review": [
    "🔍 Проверить код",
    "🔍 Санҷиши код",
    "🔍 Review code"
  ],
  "hint": [
    "💡 Подсказки",
    "💡 Маслиҳатҳо",
    "💡 Hints"
  ],
  "new": [
    "➕ Новый диалог",
    "➕ Муколамаи нав",
    "➕ New dialog"
  ],
  "tasks": [
    "🎯 Задачи",
    "🎯 Вазифаҳо",
    "🎯 Tasks"
  ],
  "quiz": [
    "📝 Мини-тест",
    "📝 Мини-тест",
    "📝 Quiz"
  ],
  "progress": [
    "📈 Прогресс",
    "📈 Пешрафт",
    "📈 Progress"
  ],
  "saved": [
    "⭐ Сохранённое",
    "⭐ Сабтшуда",
    "⭐ Saved"
  ],
  "profile": [
    "👤 Профиль",
    "👤 Профил",
    "👤 Profile"
  ],
  "history": [
    "📚 История",
    "📚 Таърих",
    "📚 History"
  ],
  "settings": [
    "⚙️ Настройки",
    "⚙️ Танзимот",
    "⚙️ Settings"
  ]
}

def aliases(key):
    return list(set(LABELS[key]))


def interface_language(user):
    lang=languages.get(user.id,'auto')
    if lang=='auto':
        lang=(user.language_code or 'ru').split('-')[0]
    return lang if lang in ('ru','tg','en') else 'ru'


def label(key,user):
    return LABELS[key][('ru','tg','en').index(interface_language(user))]
