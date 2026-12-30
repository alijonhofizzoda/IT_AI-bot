"""Локальный поиск по предоставленным материалам (RAG без внешнего API)."""
import re
from database import db, users_repo
from services.privacy import contains_secret

memory = {}


def split_material(text):
    return [text[i:i+1500] for i in range(0, len(text), 1350)]


def words(text):
    return set(re.findall(r'\w{3,}', text.lower()))


def find_chunks(query, chunks, count=3):
    terms = words(query)
    scored = [(len(terms & words(content)), title, number, content)
              for title, number, content in chunks]
    scored.sort(key=lambda item:item[0], reverse=True)
    return [(title, number, content) for score,title,number,content in scored[:count] if score>0]


async def add_material(user_id, title, text, group=False):
    if contains_secret(title+'\n'+text):
        raise ValueError('Материал похож на файл с секретами.')
    chunks=split_material(text)
    if group and not db.pool:
        raise ValueError('Для материалов группы нужна PostgreSQL.')
    if db.pool:
        await users_repo.get_user(user_id)
        group_id = None
        if group:
            group_id = await db.pool.fetchval('SELECT id FROM course_groups WHERE owner_id=$1',user_id)
            if not group_id:
                raise ValueError('Только владелец группы может загрузить общий материал.')
        total=await db.pool.fetchval('SELECT count(*) FROM documents WHERE user_id=$1',user_id)
        if total+len(chunks)>500:
            raise ValueError('Достигнут предел материалов.')
        await db.pool.executemany(
            'INSERT INTO documents(user_id,title,chunk_no,content,group_id) VALUES($1,$2,$3,$4,$5)',
            [(user_id,title,i+1,c,group_id) for i,c in enumerate(chunks)])
    else:
        rows=memory.setdefault(user_id,[])
        if len(rows)+len(chunks)>500:
            raise ValueError('Достигнут предел материалов.')
        rows.extend((title,i+1,c) for i,c in enumerate(chunks))
    return len(chunks)


async def search(user_id, query):
    if db.pool:
        rows=await db.pool.fetch('''SELECT title,chunk_no,content FROM documents
            WHERE (user_id=$1 AND group_id IS NULL)
            OR group_id IN (SELECT group_id FROM group_members WHERE user_id=$1)
            OR group_id IN (SELECT id FROM course_groups WHERE owner_id=$1)
            ORDER BY id DESC LIMIT 500''',user_id)
        chunks=[tuple(r) for r in rows]
    else:
        chunks=memory.get(user_id,[])
    return find_chunks(query,chunks)
