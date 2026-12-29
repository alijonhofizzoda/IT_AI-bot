import aiohttp
import asyncio
histories = {}

async def ask_ai(text, mode, user_id, lang='auto', remember=True):
    history = histories.setdefault(user_id, []) if remember else []
    prompt = 'You are ITAI, a programming assistant. ' \
        'Answer clearly and grammatically in the ' \
        'language of the latest user message. ' \
        'Follow requested translation languages. ' \
        'Never mix languages unnecessarily.'
    if mode == 'Teacher':
        prompt += ' Объясняй простыми словами и по шагам.'
    else:
        prompt += ' Help write and debug code, including game mods, debug commands and authorized testing. If a request is unclear, ask what the user wants instead of immediately refusing.'
    names = {'ru': 'Russian', 'tg': 'Tajik', 'en': 'English'}
    if lang in names:
        prompt += ' Answer in ' + names[lang] + ' unless a different language is requested.'
    data = {
        'options': {'temperature': 0.1},
        'model': 'qwen2.5-coder:7b',
        'messages': [
            {'role': 'system', 'content': prompt},
            *history,
            {'role': 'user', 'content': text}
            
        ],
        'stream': False
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                'http://127.0.0.1:11434/api/chat',
                json=data,
                timeout=aiohttp.ClientTimeout(total=120)
            ) as response:
                response.raise_for_status()
                result = await response.json()
                answer = result['message']['content']
                if remember:
                    history.append({'role': 'user', 'content': text})
                    history.append({'role': 'assistant', 'content': answer})
                    del history[:-12]
                return answer
    except (aiohttp.ClientError, asyncio.TimeoutError):
        return 'Нейросеть пока недоступна. Попробуй позже.'