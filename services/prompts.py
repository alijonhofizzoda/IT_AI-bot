"""Инструкции для разных режимов IT_AI."""
import re
BASE = ('You are IT_AI, a programming mentor. Answer in the language of the user. '
        'Be accurate, clear, and never invent results. Do not execute submitted code. '
        'For translations, respect the requested language. ')

RULES = {
    'Developer': 'Help write and debug code. Explain important changes and advise checking code before use.',
    'Teacher': 'Teach simple concepts step by step. Use small examples and check understanding.',
    'Error': 'Explain the error simply, identify the cause and line if possible, show a fix and prevention. If information is missing, ask for it.',
    'Quiz': 'Return only JSON object with questions: a list of exactly 5 objects, each question, options (4 strings), correct (zero-based index 0 to 3), explanation. No markdown. Check answers carefully.',
    'TaskVariant': 'Return only JSON object with scenario (one or two short sentences). Give a story for the given exercise. Do not change the exercise or numbers, do not reveal the answer.',
    'Course': 'Answer only from supplied course passages. Say when information is missing. Cite the supplied source names.',
    'Plan': 'Return only JSON: {"weeks": [{"title":"...","practice":"...","project":"..."}]}. Use exactly the requested number of weeks. No markdown.',
    'Interview': 'Act as a junior interview mentor. Give brief feedback then ask one question.',
    'Review': 'Return JSON strings in fields logic, naming, repetition, good, improvement. Explain logic, naming, repeated code, positive aspects, and one main improvement. Distinguish observations from guesses.',
}

HINTS = {
    1: 'Give exactly one guiding question. No solution or code.',
    2: 'Give the idea of the solution without code or final answer.',
    3: 'Show only a small incomplete code fragment with a gap.',
    4: 'Give a full solution and explain it step by step.',
}

TAJIK = (
    ' Use standard Tajik (тоҷикӣ), not Russian, Persian script or Uzbek. '
    'Use simple short sentences. Keep programming terms in parentheses if helpful: '
    'тағйирёбанда (variable), давр (loop), функсия (function), қимат (value). '
    'Example: "Тағйирёбанда чист?" → "Тағйирёбанда номест, ки бо он қиматро нигоҳ медорем. '
    'Масалан, x = 5." Never translate syntax like for, def, return.'
)
NAMES = {'ru': 'Russian', 'tg': 'Tajik', 'en': 'English'}
LANGUAGE_WORDS = {
    'русӣ': 'ru', 'руси': 'ru', 'rusi': 'ru', 'russki': 'ru',
    'тоҷикӣ': 'tg', 'точики': 'tg', 'tajiki': 'tg', 'tojiki': 'tg',
    'англисӣ': 'en', 'англиси': 'en', 'anglisi': 'en',
}
# Only exact, common vocabulary: no guessing when a word is unknown.
TO_RUSSIAN = {
    'фаҳмондан': 'объяснять (объяснить)', 'фахмондан': 'объяснять (объяснить)',
    'fahmondan': 'объяснять (объяснить)', 'тағйирёбанда': 'переменная',
    'қимат': 'значение', 'функсия': 'функция', 'хатогӣ': 'ошибка',
    'рӯйхат': 'список', 'давр': 'цикл',
}
TAJIK_TRANSLATION = re.compile(
    r"^\s*[«\"']?([\w -]{1,40}?)[»\"']?\s+(?:бо|ба|bo|ba)\s+"
    r"(?:забони|zaboni)\s+([\w]+)\s+(?:ч[иӣ]\s+мешавад|chi\s+meshavad|"
    r"chi\s+meshawad)\s*[?! .]*$", re.IGNORECASE
)


def tajik_translation(text):
    """Return (term, target) only for an explicit short translation question."""
    found = TAJIK_TRANSLATION.fullmatch(text)
    if found:
        term, name = found.groups()
        target = LANGUAGE_WORDS.get(name.casefold())
        if target:
            return term.strip().casefold(), target
    return None


def dictionary_answer(text, mode):
    """Dictionary translations are exact; all other questions go to the model."""
    translation = tajik_translation(text)
    if mode in ('Teacher', 'Developer') and translation and translation[1] == 'ru':
        return TO_RUSSIAN.get(translation[0])
    return None


def requested_language(text):
    translation = tajik_translation(text)
    if translation:
        return translation[1]
    text = text.casefold()
    # Language instructions, not mere mentions of a language.
    patterns = {
        'ru': r'(?:переведи|ответь|объясни)[^\n]{0,80}\bна\s+русск(?:ий|ом)\b|\b(?:translate[^\n]{0,80}into|answer in) russian\b',
        'tg': r'(?:переведи|ответь|объясни)[^\n]{0,80}\bна\s+таджикск(?:ий|ом)\b|\b(?:translate[^\n]{0,80}into|answer in) tajik\b',
        'en': r'(?:переведи|ответь|объясни)[^\n]{0,80}\bна\s+английск(?:ий|ом)\b|\b(?:translate[^\n]{0,80}into|answer in) english\b',
    }
    for lang, pattern in patterns.items():
        if re.search(pattern, text):
            return lang
    return None


def detect_language(text):
    """A small conservative hints detector, not a full language classifier."""
    # Ignore a fenced code block or appended code/diagnostic after the question.
    question = re.split(r'\x60\x60\x60|\n\n', text.casefold(), maxsplit=1)[0]
    words = set(re.findall(r'[^\W\d_]+', question))
    if re.search('[ғӣқӯҷҳ]', question):
        return 'tg'
    tajik = {'чаро','чанд','барои','мешавад','мекунад','лозим','фахмон','фахмондан','функсия','чист','хато',
             'chist','charo','chand','fahmon','fahmondan','zaboni','meshavad','meshawad','mekunad','chi','man','mexoham'}
    if len(words & tajik) >= 2 or words & {'чаро','мешавад','мекунад','фахмондан','chist','fahmondan'}:
        return 'tg'
    if words & {'что','как','почему','объясни','исправь','проверь','сколько','это','делает','чему'}:
        return 'ru'
    if words & {'what','how','why','explain','please','translate','which','difference','write','show'}:
        return 'en'
    return 'auto'


def build_prompt(mode, lang='auto', hint_step=1, text=''):
    rule = HINTS.get(hint_step, HINTS[1]) if mode == 'Hint' else RULES.get(mode, RULES['Developer'])
    if mode == 'Interview' and hint_step >= 5:
        rule = 'Finish interview: summarize strengths, weaknesses and topics to practice. Do not ask another question.'
    prompt = BASE + rule
    target = requested_language(text) if mode in ('Developer', 'Teacher') else None
    answer_lang = target or (detect_language(text) if lang == 'auto' else lang)
    if target:
        prompt += ' The latest user explicitly requested ' + NAMES[target] + '. Use that language regardless of prior messages or profile.'
        if tajik_translation(text):
            prompt += ' This is a vocabulary translation question; return just the translated word or phrase.'
    elif answer_lang in NAMES:
        prompt += ' Answer in ' + NAMES[answer_lang] + ' unless a different language is requested. Prior messages do not determine the current answer language.'
    if answer_lang == 'tg':
        prompt += TAJIK
    return prompt
