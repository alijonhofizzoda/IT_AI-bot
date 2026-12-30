"""Поток Ollama: собираем ответ и обновляем предпросмотр не чаще раза в секунду."""
import json
import time


async def collect_stream(response, notify):
    chunks=[]
    last=0
    finished=False
    async for raw in response.content:
        if not raw.strip():
            continue
        item=json.loads(raw)
        if item.get('error'):
            raise ValueError('Ollama stream error')
        piece=item.get('message',{}).get('content','')
        if piece:
            chunks.append(piece)
            now=time.monotonic()
            if now-last>=1.2:
                await notify(''.join(chunks))
                last=now
        if item.get('done'):
            finished=True
            break
    if not finished:
        raise ValueError('Неполный ответ модели')
    return ''.join(chunks)
