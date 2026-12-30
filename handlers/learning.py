from services.menu_labels import aliases, label
"""Профиль, проверяемые задачи и мини-тесты."""
import json
import secrets
from datetime import date, timedelta
from pathlib import Path

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from database import db, users_repo, learning_repo
from services.privacy import contains_secret
from services.formatting import send_answer
from services.ai_service import ask_ai
from services.schemas import QuizSet, TaskVariant
from pydantic import ValidationError

router = Router()
router.message.filter(F.chat.type == 'private')
bank = json.loads((Path(__file__).resolve().parents[1] / 'data' / 'tasks.json').read_text(encoding='utf-8'))
levels = {'beginner': 'Начинающий', 'intermediate': 'Средний', 'advanced': 'Продвинутый'}
profiles = {}
active_tasks = {}
quizzes = {}
attempts = {}
results = {}


def clear_learning(user_id):
    for data in (profiles, active_tasks, quizzes, attempts, results):
        data.pop(user_id, None)


async def profile_data(user_id):
    if db.pool:
        return dict(await users_repo.get_user(user_id))
    return profiles.setdefault(user_id,
        {'level':'beginner', 'programming_language':'Python', 'goal':''})


async def update_profile(user_id, field, value):
    if db.pool:
        await learning_repo.set_profile(user_id, field, value)
    else:
        (await profile_data(user_id))[field] = value


@router.message(Command('profile'))
@router.message(F.text.in_(aliases('profile')))
async def profile(message: Message):
    data = await profile_data(message.from_user.id)
    await message.answer(
        f"👤 Твой профиль\nУровень: {levels.get(data['level'], data['level'])}\n"
        f"Язык: {data['programming_language']}\nЦель: {data['goal'] or 'Не указана'}\n\n"
        "/level beginner|intermediate|advanced\n/learn Python\n/goal Моя цель"
    )


@router.message(Command('level'))
async def level(message: Message):
    parts = message.text.split()
    if len(parts) != 2 or parts[1] not in levels:
        await message.answer('Выбери: /level beginner, /level intermediate или /level advanced')
        return
    await update_profile(message.from_user.id, 'level', parts[1])
    await message.answer('Уровень сохранён: '+levels[parts[1]])


@router.message(Command('learn'))
async def learn(message: Message):
    parts = message.text.split(maxsplit=1)
    if len(parts)!=2 or len(parts[1])>40 or contains_secret(parts[1]):
        await message.answer('Напиши язык программирования, например /learn Python')
        return
    await update_profile(message.from_user.id, 'programming_language', parts[1])
    await message.answer('Язык программирования сохранён.')


@router.message(Command('goal'))
async def goal(message: Message):
    parts = message.text.split(maxsplit=1)
    if len(parts)!=2 or len(parts[1])>200 or contains_secret(parts[1]):
        await message.answer('Напиши цель до 200 символов без секретов: /goal Сдать экзамен')
        return
    await update_profile(message.from_user.id, 'goal', parts[1])
    await message.answer('Цель сохранена.')


@router.message(Command('task'))
@router.message(F.text.in_(aliases('tasks')))
async def task(message: Message):
    parts = message.text.split()
    user_id = message.from_user.id
    data = await profile_data(user_id)
    topic = parts[1].lower() if message.text.startswith('/task') and len(parts)>1 else 'python'
    level = parts[2].lower() if len(parts)>2 else data['level']
    choices = [t for t in bank['tasks'] if t['topic']==topic and t['level']==level]
    if not choices:
        await message.answer('Темы: python, oop, sql. Уровни: beginner, intermediate, advanced. Пример: /task python beginner')
        return
    chosen = secrets.choice(choices)
    active_tasks[user_id] = chosen
    await message.answer('🎯 Задача по '+bank['topics'][topic]+'\n\n'+chosen['question']+
                         '\n\nОтветь командой /answer ТВОЙ_ОТВЕТ. Для помощи используй /hint.')


@router.message(Command('answer'))
async def answer(message: Message):
    user_id = message.from_user.id
    chosen = active_tasks.get(user_id)
    parts = message.text.split(maxsplit=1)
    if not chosen or len(parts)!=2:
        await message.answer('Сначала выбери /task, потом /answer ТВОЙ_ОТВЕТ.')
        return
    received = parts[1].strip().casefold()
    correct = received == chosen['answer'].casefold()
    if db.pool:
        await learning_repo.record_attempt(user_id, chosen, correct)
    else:
        attempts.setdefault(user_id, []).append((chosen['id'], correct, date.today()))
    if correct:
        active_tasks.pop(user_id, None)
        await message.answer('✅ Верно! Задача засчитана.')
    else:
        await message.answer('Пока неверно. Попробуй ещё раз или попроси подсказку.')


async def show_question(message, session):
    item = session['questions'][session['index']]
    buttons = [[InlineKeyboardButton(text=f'{i+1}. {option}', callback_data=f"q:{session['id']}:{session['index']}:{i}")]
               for i,option in enumerate(item['options'])]
    await message.answer(f"📝 {session['index']+1}/5. {item['q']}",
                         reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))


@router.message(Command('quiz'))
@router.message(F.text.in_(aliases('quiz')))
async def quiz(message: Message):
    parts = message.text.split()
    topic = parts[1].lower() if message.text.startswith('/quiz') and len(parts)>1 else 'python'
    if topic not in bank['quiz']:
        await message.answer('Выбери тему: /quiz python, /quiz oop или /quiz sql')
        return
    content = bank['quiz'][topic]
    assert len(content)==5 and all(len(q['options'])==4 and 0<=q['correct']<4 for q in content)
    session = {'id':secrets.token_hex(4),'topic':topic,'questions':content,'index':0,'correct':0}
    quizzes[message.from_user.id]=session
    await show_question(message,session)


@router.callback_query(F.data.startswith('q:'))
async def quiz_answer(callback: CallbackQuery):
    await callback.answer()
    session=quizzes.get(callback.from_user.id)
    parts=callback.data.split(':')
    if not session or len(parts)!=4 or parts[1]!=session['id'] or parts[2]!=str(session['index']) or not parts[3].isdigit():
        return
    choice=int(parts[3])
    if choice not in range(4):
        return
    item=session['questions'][session['index']]
    correct=choice==item['correct']
    session['correct']+=int(correct)
    session['index']+=1
    await callback.message.answer(('✅ Верно. ' if correct else '❌ Неверно. ')+item['explain'])
    if session['index']<5:
        await show_question(callback.message,session)
        return
    user_id=callback.from_user.id
    quizzes.pop(user_id,None)
    if db.pool:
        await learning_repo.record_quiz(user_id,session['topic'],session['correct'],5)
    else:
        results.setdefault(user_id,[]).append((session['topic'],session['correct'],5,date.today()))
    await callback.message.answer(f"📊 Результат: {session['correct']} из 5. /progress — прогресс.")


@router.message(Command('progress'))
@router.message(F.text.in_(aliases('progress')))
async def progress(message: Message):
    user_id=message.from_user.id
    if db.pool:
        solved, total, rows, days=await learning_repo.progress(user_id)
        topics={r['topic']:[r['correct'],r['total']] for r in rows}
    else:
        records=attempts.get(user_id,[])
        solved=len({r[0] for r in records if r[1]})
        total=len(records)
        quizzes_done=results.get(user_id,[])
        days=[r[2] for r in records]+[r[3] for r in quizzes_done]
        topics={}
        for topic,correct,count,_ in quizzes_done:
            row=topics.setdefault(topic,[0,0])
            row[0]+=correct
            row[1]+=count
    days=set(days)
    day=date.today() if date.today() in days else date.today()-timedelta(days=1)
    streak=0
    while day in days:
        streak+=1
        day-=timedelta(days=1)
    text=f'📈 Прогресс\nРешено задач: {solved}\nПопыток: {total}\nСерия дней: {streak}'
    for topic, (correct,count) in topics.items():
        text+=f"\n{bank['topics'].get(topic,topic)}: {correct}/{count}"+(' — стоит повторить' if correct*2<count else '')
    if not db.pool:
        text+='\nПока данные сохраняются только до перезапуска.'
    await message.answer(text)


@router.callback_query(F.data.startswith('rate:'))
async def rate(callback: CallbackQuery):
    await callback.answer()
    parts=callback.data.split(':')
    if not db.pool or len(parts)!=3 or not parts[1].isdigit() or parts[2] not in ('1','-1'):
        return
    if await learning_repo.rate_answer(callback.from_user.id,int(parts[1]),int(parts[2])):
        await callback.message.answer('Спасибо за оценку!')


@router.callback_query(F.data.startswith('save:'))
async def save(callback: CallbackQuery):
    await callback.answer()
    parts=callback.data.split(':')
    if not db.pool or len(parts)!=2 or not parts[1].isdigit():
        return
    categories={'func':'Функции','oop':'ООП','sql':'SQL','errors':'Ошибки'}
    buttons=[[InlineKeyboardButton(text=label,callback_data=f"savecat:{parts[1]}:{key}")]
             for key,label in categories.items()]
    await callback.message.answer('Выбери папку:',reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))


@router.callback_query(F.data.startswith('savecat:'))
async def save_category(callback: CallbackQuery):
    await callback.answer()
    parts=callback.data.split(':')
    categories={'func':'Функции','oop':'ООП','sql':'SQL','errors':'Ошибки'}
    if not db.pool or len(parts)!=3 or not parts[1].isdigit() or parts[2] not in categories:
        return
    if await learning_repo.save_answer(callback.from_user.id,int(parts[1]),categories[parts[2]]):
        await callback.message.answer('⭐ Ответ сохранён.')


@router.message(Command('saved'))
@router.message(F.text.in_(aliases('saved')))
async def saved(message: Message):
    if not db.pool:
        await message.answer('Сохранённое доступно после подключения PostgreSQL.')
        return
    query=message.text.split(maxsplit=1)[1] if message.text.startswith('/saved ') else ''
    rows=await learning_repo.list_saved(message.from_user.id,query)
    if not rows:
        await message.answer('Ничего не найдено. Нажми «Сохранить» под ответом.')
        return
    text='⭐ Сохранённые ответы'
    for row in rows:
        text+=f"\n\n/saved_open {row['message_id']} | {row['category']}\n{row['content'][:120]}"
    await send_answer(message,text)


@router.message(Command('saved_open'))
async def saved_open(message: Message):
    parts=message.text.split()
    if not db.pool or len(parts)!=2 or not parts[1].isdigit() or int(parts[1])>9223372036854775807:
        return
    content=await learning_repo.open_saved(message.from_user.id,int(parts[1]))
    if content:
        await send_answer(message,content)
    else:
        await message.answer('Ответ не найден.')

@router.message(Command('quiz_ai'))
async def quiz_ai(message: Message):
    parts=message.text.split()
    topic=parts[1].lower() if len(parts)>1 else 'python'
    if topic not in bank['topics']:
        await message.answer('Выбери тему: /quiz_ai python, /quiz_ai oop, /quiz_ai sql')
        return
    await message.answer('⏳ AI составляет 5 вопросов. Ответы модели могут ошибаться; обычный /quiz использует проверенный банк.')
    generated=await ask_ai('Тема: '+bank['topics'][topic], 'Quiz',message.from_user.id,remember=False)
    try:
        raw=generated.strip()
        if raw.startswith('```') and raw.endswith('```'):
            raw='\n'.join(raw.splitlines()[1:-1])
        parsed=QuizSet.model_validate_json(raw)
        questions=[{'q':q.question,'options':q.options,'correct':q.correct,'explain':q.explanation} for q in parsed.questions]
        session_topic='AI:'+topic
    except (ValidationError,ValueError):
        await message.answer('Формат AI-теста не прошёл проверку. Использую проверенный банк.')
        questions=bank['quiz'][topic]
        session_topic=topic
    session={'id':secrets.token_hex(4),'topic':session_topic,'questions':questions,'index':0,'correct':0}
    quizzes[message.from_user.id]=session
    await show_question(message,session)


@router.message(Command('task_ai'))
async def task_ai(message: Message):
    parts=message.text.split()
    user_id=message.from_user.id
    topic=parts[1].lower() if len(parts)>1 else 'python'
    profile=await profile_data(user_id)
    level=parts[2].lower() if len(parts)>2 else profile['level']
    tasks=[t for t in bank['tasks'] if t['topic']==topic and t['level']==level]
    if not tasks:
        await message.answer('Пример: /task_ai python beginner')
        return
    selected=secrets.choice(tasks)
    await message.answer('⏳ AI придумывает сюжет для проверенной задачи.')
    answer=await ask_ai('Исходная задача: '+selected['question'],'TaskVariant',user_id,remember=False)
    scenario=''
    try:
        raw=answer.strip()
        if raw.startswith('```') and raw.endswith('```'):
            raw='\n'.join(raw.splitlines()[1:-1])
        scenario=TaskVariant.model_validate_json(raw).scenario
    except (ValidationError,ValueError):
        pass
    active_tasks[user_id]=selected
    await message.answer('🎯 Задача '+selected['id']+'\n'+(scenario+'\n\n' if scenario else '')+
                         'Проверенный вопрос: '+selected['question']+'\n/answer ТВОЙ_ОТВЕТ')
