"""Ruff проверяет исходный текст, но никогда не запускает его."""
import asyncio
import subprocess
import sys
import importlib.util


async def ruff_report(code):
    if importlib.util.find_spec('ruff') is None:
        return 'Ruff не установлен.'
    if len(code.encode('utf-8'))>8000:
        return 'Ruff: фрагмент превышает 8 КБ.'
    try:
        result=await asyncio.to_thread(
            subprocess.run,
            [sys.executable,'-m','ruff','check','--isolated','--no-cache',
             '--output-format','concise','--stdin-filename','snippet.py','-'],
            input=code,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=8
        )
        if result.returncode==0:
            return 'Ruff: замечаний по выбранным правилам нет.'
        if result.returncode==1:
            return 'Ruff:\n'+result.stdout[:3000]
        return 'Ruff: не удалось выполнить статическую проверку.'
    except (OSError,subprocess.TimeoutExpired):
        return 'Ruff: проверка недоступна.'
