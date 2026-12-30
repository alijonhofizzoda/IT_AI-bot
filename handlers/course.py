"""Добровольные учебные группы и вопросы преподавателю."""
from datetime import date
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from database import db, course_repo
from handlers.learning import bank, active_tasks
from services.privacy import contains_secret
from services.formatting import send_answer

router=Router()
router.message.filter(F.chat.type=='private')


async def available(message):
    if not db.pool:
        await message.answer('Для групп нужна PostgreSQL.')
        return False
    return True


@router.message(Command('groups'))
async def groups(message: Message):
    await message.answer(
        '👥 Группы курса\n/group_create Название — создать группу\n/group_join КОД — вступить\n'
        'Отправь конспект .md/.txt с подписью /course_material — он будет доступен твоей группе.\\n/daily — задача дня\n/ranking — рейтинг недели\n/ask_teacher ВОПРОС — передать вопрос преподавателю\n'
        '/my_questions — ответы\n/teacher_questions — вопросы своей группы\n/teacher_reply ID ОТВЕТ\n'
        '/teacher_report — сводка тем\n/share ID РЕШЕНИЕ — поделиться после своего решения\n/solutions ID — посмотреть решения'
    )


@router.message(Command('group_create'))
async def create(message: Message):
    if not await available(message): return
    parts=message.text.split(maxsplit=1)
    if len(parts)!=2 or len(parts[1])>80 or contains_secret(parts[1]):
        await message.answer('Пример: /group_create Python Class')
        return
    group=await course_repo.create_group(message.from_user.id,parts[1])
    if not group:
        await message.answer('У тебя уже есть группа.')
        return
    await message.answer(f"👥 Группа создана. Код входа: {group['code']}. Передай его только своим ученикам.")


@router.message(Command('group_join'))
async def join(message: Message):
    if not await available(message): return
    parts=message.text.split()
    if len(parts)!=2 or len(parts[1])!=8:
        await message.answer('Ввод кода означает согласие вступить в группу. Преподаватель видит только вопросы, которые ты сам отправишь, и общую сводку результатов. /group_join КОД')
        return
    group=await course_repo.join_group(message.from_user.id,parts[1].upper())
    await message.answer('✅ Ты в группе. Личная история не передаётся.' if group else 'Код группы не найден.')


@router.message(Command('daily'))
async def daily(message: Message):
    if not await available(message): return
    if not await course_repo.group_for(message.from_user.id):
        await message.answer('Сначала вступи в группу.')
        return
    task=bank['tasks'][date.today().toordinal()%len(bank['tasks'])]
    active_tasks[message.from_user.id]=task
    await message.answer('🎯 Задача дня '+task['id']+'\n'+task['question']+'\n/answer ТВОЙ_ОТВЕТ')


@router.message(Command('ranking'))
async def ranking(message: Message):
    if not await available(message): return
    rows=await course_repo.ranking(message.from_user.id)
    if not rows:
        await message.answer('Сначала вступи в группу.')
        return
    text='🏆 Рейтинг недели по проверенным задачам (анонимно)'
    for i,row in enumerate(rows,1):
        label='Ты' if row['user_id']==message.from_user.id else 'Ученик'
        text+=f"\n{i}. {label}: {row['score']}"
    await message.answer(text)


@router.message(Command('ask_teacher'))
async def question(message: Message):
    if not await available(message): return
    parts=message.text.split(maxsplit=1)
    if len(parts)!=2 or len(parts[1])>1000 or contains_secret(parts[1]):
        await message.answer('Пример: /ask_teacher Почему возникает ошибка? Только этот текст будет виден преподавателю.')
        return
    result=await course_repo.ask_teacher(message.from_user.id, parts[1])
    await message.answer('Вопрос передан в список преподавателя. /my_questions' if result else 'Сначала вступи в группу.')


@router.message(Command('my_questions'))
async def my_questions(message: Message):
    if not await available(message): return
    rows=await course_repo.my_questions(message.from_user.id)
    await send_answer(message,'\n\n'.join(f"#{r['id']}: {r['content']}\nОтвет: {r['reply'] or 'Ожидается'}" for r in rows) or 'Вопросов нет.')


@router.message(Command('teacher_questions'))
async def teacher_questions(message: Message):
    if not await available(message): return
    rows=await course_repo.teacher_questions(message.from_user.id)
    await send_answer(message,'\n\n'.join(f"#{r['id']}: {r['content']}\nОтвет: {r['reply'] or 'Нет'}" for r in rows) or 'Вопросов нет или ты не владелец группы.')


@router.message(Command('teacher_reply'))
async def teacher_reply(message: Message):
    if not await available(message): return
    parts=message.text.split(maxsplit=2)
    if len(parts)!=3 or not parts[1].isdigit() or int(parts[1])>9223372036854775807 or len(parts[2])>2000 or contains_secret(parts[2]):
        await message.answer('Пример: /teacher_reply 1 Объяснение')
        return
    result=await course_repo.teacher_reply(message.from_user.id,int(parts[1]),parts[2])
    await message.answer('Ответ сохранён. Ученик увидит его в /my_questions.' if result else 'Нет доступа к вопросу.')


@router.message(Command('teacher_report'))
async def report(message: Message):
    if not await available(message): return
    rows=await course_repo.teacher_report(message.from_user.id)
    text='📈 Общая статистика группы по мини-тестам (без имён и личной истории)'
    if not rows:
        text+='\nПока недостаточно результатов.'
    for row in rows:
        text+=f"\n{row['topic']}: {row['correct']}/{row['total']}"
    await message.answer(text)


@router.message(Command('share'))
async def share(message: Message):
    if not await available(message): return
    parts=message.text.split(maxsplit=2)
    if len(parts)!=3 or len(parts[2])>2000 or contains_secret(parts[2]):
        await message.answer('Пример /share py-1 Моё объяснение. Текст увидят решившие задачу участники группы.')
        return
    result=await course_repo.share(message.from_user.id,parts[1],parts[2])
    await message.answer('Решение сохранено.' if result else 'Сначала реши задачу и вступи в группу.')


@router.message(Command('solutions'))
async def solutions(message: Message):
    if not await available(message): return
    parts=message.text.split()
    if len(parts)!=2:
        await message.answer('/solutions ID задачи')
        return
    rows=await course_repo.solutions(message.from_user.id,parts[1])
    await send_answer(message,'\n\n'.join(r['content'] for r in rows) or 'Решений нет или сначала нужно решить задачу самому.')
