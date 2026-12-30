"""Учебные группы. Приватная история никогда не передаётся преподавателю."""
import secrets
from database import db, users_repo


async def group_for(user_id):
    return await db.pool.fetchrow("""SELECT g.* FROM course_groups g
        JOIN group_members m ON m.group_id=g.id WHERE m.user_id=$1""",user_id)


async def create_group(user_id,title):
    await users_repo.get_user(user_id)
    if await db.pool.fetchval('SELECT id FROM course_groups WHERE owner_id=$1',user_id):
        return None
    code=secrets.token_hex(4).upper()
    async with db.pool.acquire() as c:
        async with c.transaction():
            group=await c.fetchrow('INSERT INTO course_groups(owner_id,code,title) VALUES($1,$2,$3) RETURNING *',user_id,code,title)
            await c.execute('INSERT INTO group_members(user_id,group_id) VALUES($1,$2) ON CONFLICT(user_id) DO UPDATE SET group_id=EXCLUDED.group_id,joined_at=now()',user_id,group['id'])
    return group


async def join_group(user_id,code):
    await users_repo.get_user(user_id)
    return await db.pool.fetchval("""INSERT INTO group_members(user_id,group_id)
        SELECT $1,id FROM course_groups WHERE code=$2
        ON CONFLICT(user_id) DO UPDATE SET group_id=EXCLUDED.group_id,joined_at=now()
        RETURNING group_id""",user_id,code)


async def ranking(user_id):
    return await db.pool.fetch("""SELECT m.user_id,count(DISTINCT a.task_id) AS score
        FROM group_members m
        LEFT JOIN attempts a ON a.user_id=m.user_id AND a.correct AND a.created_at>=now()-interval '7 days'
        WHERE m.group_id=(SELECT group_id FROM group_members WHERE user_id=$1)
        GROUP BY m.user_id ORDER BY score DESC,m.user_id LIMIT 20""",user_id)


async def ask_teacher(user_id,content):
    return await db.pool.fetchval("""INSERT INTO teacher_questions(group_id,student_id,content)
        SELECT group_id,$1,$2 FROM group_members WHERE user_id=$1 RETURNING id""",user_id,content)


async def teacher_questions(user_id):
    return await db.pool.fetch("""SELECT q.id,q.content,q.reply FROM teacher_questions q
        JOIN course_groups g ON g.id=q.group_id WHERE g.owner_id=$1 ORDER BY q.id DESC LIMIT 10""",user_id)


async def teacher_reply(user_id,question_id,content):
    return await db.pool.fetchval("""UPDATE teacher_questions q SET reply=$3 FROM course_groups g
        WHERE q.group_id=g.id AND g.owner_id=$1 AND q.id=$2 RETURNING q.id""",user_id,question_id,content)


async def my_questions(user_id):
    return await db.pool.fetch('SELECT id,content,reply FROM teacher_questions WHERE student_id=$1 ORDER BY id DESC LIMIT 10',user_id)


async def teacher_report(user_id):
    # Только агрегированные результаты участников, не сообщения.
    return await db.pool.fetch("""SELECT q.topic,sum(q.correct) AS correct,sum(q.total) AS total
        FROM course_groups g JOIN group_members m ON m.group_id=g.id
        JOIN quiz_results q ON q.user_id=m.user_id
        WHERE g.owner_id=$1 GROUP BY q.topic HAVING count(DISTINCT m.user_id)>=2""",user_id)


async def share(user_id,task_id,content):
    return await db.pool.fetchval("""INSERT INTO shared_solutions(group_id,task_id,user_id,content)
        SELECT m.group_id,$2,$1,$3 FROM group_members m
        WHERE m.user_id=$1 AND EXISTS (SELECT 1 FROM attempts WHERE user_id=$1 AND task_id=$2 AND correct)
        ON CONFLICT(group_id,task_id,user_id) DO UPDATE SET content=EXCLUDED.content RETURNING task_id""",user_id,task_id,content)


async def solutions(user_id,task_id):
    return await db.pool.fetch("""SELECT s.content FROM shared_solutions s JOIN group_members m ON m.group_id=s.group_id
        WHERE m.user_id=$1 AND s.task_id=$2
        AND EXISTS(SELECT 1 FROM attempts WHERE user_id=$1 AND task_id=$2 AND correct) LIMIT 10""",user_id,task_id)
