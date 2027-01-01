"""Optional, explicitly enabled cloud inference for Telegram (not deployed)."""
import os
import json
from urllib.parse import urlsplit
import aiohttp

consented = set()
DEFAULT_SERVER = 'https://itai-cloud.itai-code-assistant.workers.dev'


def cloud_enabled():
    return os.getenv('ITAI_BOT_BACKEND', 'local') == 'cloud'


def cloud_address():
    url = os.getenv('ITAI_MENTOR_SERVER', DEFAULT_SERVER).rstrip('/')
    parts = urlsplit(url)
    if parts.scheme != 'https' or not parts.hostname or parts.username or parts.password or parts.path or parts.query or parts.fragment:
        raise ValueError('Cloud server must be an HTTPS origin.')
    return url


def mentor_payload(data):
    # Do not send prior chats, Telegram IDs or personal profile data to the provider.
    messages = data['messages']
    prompt, text = messages[0]['content'], messages[-1]['content']
    if len(prompt.encode('utf-8')) > 4000 or len(text.encode('utf-8')) > 8000:
        raise ValueError('Cloud request too large.')
    return {'prompt': prompt, 'text': text}


async def request_cloud(data):
    key = os.getenv('ITAI_MENTOR_API_KEY', '')
    if not key or len(key) < 32:
        raise ValueError('Cloud mentor key not configured.')
    body = json.dumps(mentor_payload(data), ensure_ascii=False).encode('utf-8')
    if len(body) > 20000:
        raise ValueError('Cloud request too large.')
    async with aiohttp.ClientSession() as session:
        async with session.post(cloud_address()+'/api/mentor',
                                headers={'Authorization': 'Bearer '+key, 'Content-Type':'application/json'},
                                data=body, allow_redirects=False,
                                timeout=aiohttp.ClientTimeout(total=120)) as response:
            response.raise_for_status()
            answer = (await response.json()).get('answer')
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError('Empty cloud response.')
            return answer
