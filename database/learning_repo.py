"""Профиль, задачи, сохранённые ответы и результаты мини-тестов."""
from database import db, users_repo


async def set_profile(user_id, field, value):
    await users_repo.get_user(user_id)
    queries = {
        'level': 'UPDATE users SET level=$2 WHERE telegram_id=$1',
        'programming_language': 'UPDATE users SET programming_language=$2 WHERE telegram_id=$1',
        'goal': 'UPDATE users SET goal=$2 WHERE telegram_id=$1'
    }
    await db.pool.execute(queries[field], user_id, value)


async def record_attempt(user_id, task, correct, hints=0):
    await users_repo.get_user(user_id)
    async with db.pool.acquire() as connection:
        async with connection.transaction():
            await connection.execute('INSERT INTO topics(id,title) VALUES($1,$2) ON CONFLICT DO NOTHING',
                                     task['topic'], task['topic'])
            await connection.execute(
                'INSERT INTO tasks(id,topic_id,level,question,expected_answer) VALUES($1,$2,$3,$4,$5) ON CONFLICT DO NOTHING',
                task['id'],task['topic'],task['level'],task['question'],task['answer'])
            await connection.execute(
                'INSERT INTO attempts(user_id,task_id,correct,hints) VALUES($1,$2,$3,$4)',
                user_id,task['id'],correct,hints)


async def record_quiz(user_id, topic, correct, total):
    await users_repo.get_user(user_id)
    await db.pool.execute('INSERT INTO quiz_results(user_id,topic,correct,total) VALUES($1,$2,$3,$4)',
                          user_id,topic,correct,total)


async def progress(user_id):
    solved=await db.pool.fetchval('SELECT count(DISTINCT task_id) FROM attempts WHERE user_id=$1 AND correct',user_id)
    attempts=await db.pool.fetchval('SELECT count(*) FROM attempts WHERE user_id=$1',user_id)
    results=await db.pool.fetch('SELECT topic,sum(correct) AS correct,sum(total) AS total FROM quiz_results WHERE user_id=$1 GROUP BY topic',user_id)
    days=await db.pool.fetch("""SELECT DISTINCT activity::date AS day
        FROM (SELECT created_at AS activity FROM attempts WHERE user_id=$1
              UNION ALL SELECT created_at FROM quiz_results WHERE user_id=$1) a
        ORDER BY day DESC""",user_id)
    return solved, attempts, results, [row['day'] for row in days]


async def save_answer(user_id, message_id, category):
    return await db.pool.fetchval("""INSERT INTO saved_answers(user_id,message_id,category)
        SELECT $1,m.id,$3 FROM messages m JOIN dialogs d ON d.id=m.dialog_id
        WHERE m.id=$2 AND d.user_id=$1 AND m.role='assistant'
        ON CONFLICT(user_id,message_id) DO UPDATE SET category=EXCLUDED.category RETURNING message_id""",
        user_id,message_id,category)


async def rate_answer(user_id, message_id, rating):
    return await db.pool.fetchval("""INSERT INTO feedback(user_id,message_id,rating)
        SELECT $1,m.id,$3 FROM messages m JOIN dialogs d ON d.id=m.dialog_id
        WHERE m.id=$2 AND d.user_id=$1 AND m.role='assistant'
        ON CONFLICT(user_id,message_id) DO UPDATE SET rating=EXCLUDED.rating RETURNING message_id""",
        user_id,message_id,rating)


async def list_saved(user_id, query=''):
    return await db.pool.fetch("""SELECT s.message_id,s.category,m.content
        FROM saved_answers s JOIN messages m ON m.id=s.message_id
        WHERE s.user_id=$1 AND (m.content ILIKE $2 OR s.category ILIKE $2)
        ORDER BY s.created_at DESC LIMIT 10""",user_id,'%'+query+'%')


async def open_saved(user_id,message_id):
    return await db.pool.fetchval("""SELECT m.content FROM saved_answers s
        JOIN messages m ON m.id=s.message_id WHERE s.user_id=$1 AND s.message_id=$2""",user_id,message_id)
