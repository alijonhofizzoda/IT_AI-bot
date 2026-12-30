"""Каркас Docker-проверки. По умолчанию отключён: Docker ещё не проверен."""
import asyncio
import json
import os
import shutil
import uuid

IMAGE = 'itai-python-sandbox:local'


async def _bounded(stream, limit=20000):
    chunks=[]
    size=0
    while True:
        data=await stream.read(4096)
        if not data:
            return b''.join(chunks)
        size+=len(data)
        if size>limit:
            raise ValueError('Превышен лимит вывода.')
        chunks.append(data)


async def check_case(code, input_text, expected):
    if os.getenv('ITAI_SANDBOX_READY')!='1':
        return {'status':'disabled','message':'Docker-проверка пока отключена.'}
    if not shutil.which('docker'):
        return {'status':'disabled','message':'Docker не установлен.'}
    if len(code.encode('utf-8'))>8000 or len(input_text.encode('utf-8'))>4000:
        return {'status':'error','message':'Превышен лимит ввода.'}
    name='itai-check-'+uuid.uuid4().hex
    process=None
    try:
        process=await asyncio.create_subprocess_exec(
            'docker','run','--rm','--pull','never','--name',name,
            '--network','none','--read-only','--cap-drop','ALL',
            '--security-opt','no-new-privileges','--pids-limit','32',
            '--memory','128m','--memory-swap','128m','--cpus','0.5',
            '--user','65534:65534','--tmpfs','/tmp:rw,nosuid,noexec,size=16m',
            '--log-driver','none','-i',IMAGE,
            stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        payload=json.dumps({'code':code,'input':input_text},ensure_ascii=False).encode()
        async def communicate():
            process.stdin.write(payload)
            await process.stdin.drain()
            process.stdin.close()
            out,err=await asyncio.gather(_bounded(process.stdout),_bounded(process.stderr))
            await process.wait()
            return out
        data=await asyncio.wait_for(communicate(),timeout=12)
        if process.returncode!=0:
            return {'status':'error','message':'Контейнер не выполнил проверку.'}
        result=json.loads(data.decode('utf-8'))
        if not result.get('ok'):
            return {'status':'error','message':str(result.get('error','Ошибка'))[:1000]}
        return {'status':'passed' if result.get('output','').strip()==expected.strip() else 'failed'}
    except (asyncio.TimeoutError,ValueError,OSError,json.JSONDecodeError):
        return {'status':'error','message':'Ошибка или превышен лимит проверки.'}
    finally:
        # Удаляем только контейнер с уникальным именем данной проверки.
        if process and process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass
            await process.wait()
        cleanup=await asyncio.create_subprocess_exec('docker','rm','-f',name,
                              stdout=asyncio.subprocess.DEVNULL,stderr=asyncio.subprocess.DEVNULL)
        try:
            await asyncio.wait_for(cleanup.wait(),timeout=5)
        except asyncio.TimeoutError:
            cleanup.kill()
            await cleanup.wait()
