"""Сравнение ответов локальной модели с эталонами. Запускать без спешки."""
import argparse
import asyncio
import json
from pathlib import Path

from services.ai_service import ask_ai

ROOT=Path(__file__).resolve().parent


async def main(per_language, language=None):
    questions=json.loads((ROOT/'data/quality_questions.json').read_text(encoding='utf-8'))
    seen={}
    results=[]
    for item in questions:
        lang=item['lang']
        if language and lang != language:
            continue
        if per_language and seen.get(lang,0)>=per_language:
            continue
        seen[lang]=seen.get(lang,0)+1
        answer=await ask_ai(item['question'],'Teacher',0,lang,remember=False)
        results.append({**item,'actual':answer,'human_score':None})
        print(f'[{lang}] Вопрос {seen[lang]} проверен',flush=True)
    target=ROOT/'data/quality_results.json'
    target.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Сравни actual с expected и выстави human_score вручную:',target)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--per-language',type=int,default=1)
    parser.add_argument('--language',choices=('ru','tg','en','auto'))
    args=parser.parse_args()
    if args.per_language<0:
        raise SystemExit('Нужно число 0 или больше.')
    asyncio.run(main(args.per_language,args.language))
