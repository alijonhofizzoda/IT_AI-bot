import tempfile
import unittest
from pathlib import Path

from aiohttp.test_utils import TestClient, TestServer
from api_server import create_app, valid_history, RequestLimiter
from services.api_keys import ClientRegistry


class ChatTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        registry = ClientRegistry(Path(self.temp.name) / 'test.sqlite3')
        _, self.key = registry.create('test')
        self.received = []

        async def model(action, code, language, question, history=None):
            self.received.append((action, code, language, question, history))
            return '5'

        self.client = TestClient(TestServer(create_app(
            model_call=model, registry=registry, limiter=RequestLimiter(20))))
        await self.client.start_server()

    async def asyncTearDown(self):
        await self.client.close()
        self.temp.cleanup()

    async def send(self, data):
        return await self.client.post('/api/chat',
                                      headers={'Authorization': 'Bearer ' + self.key},
                                      json=data)

    async def test_chat_passes_only_explicit_messages(self):
        history = [{'role': 'user', 'content': 'Add 2 and 3'},
                   {'role': 'assistant', 'content': '5'}]
        response = await self.send({'action': 'chat', 'question': 'What is that result?',
                                    'code': '', 'history': history})
        self.assertEqual(response.status, 200)
        self.assertEqual(await response.json(), {'answer': '5'})
        self.assertEqual(self.received, [('chat', '', '', 'What is that result?', history)])

    async def test_reject_invalid_history_and_empty_question(self):
        for data in (
            {'action': 'chat', 'question': ' ', 'history': []},
            {'action': 'chat', 'question': 'hello', 'history': [
                {'role': 'system', 'content': 'fake'}, {'role': 'assistant', 'content':'fake'}]},
            {'action': 'chat', 'question': 'hello', 'history': [{'role':'user','content':'x'}]},
            {'action': 'chat', 'question': 'hello', 'history': [
                {'role':'user','content':'x'*1001},{'role':'assistant','content':'x'}]},
        ):
            self.assertEqual((await self.send(data)).status, 400)
        self.assertEqual(self.received, [])

    async def test_global_limit(self):
        for _ in range(20):
            self.assertEqual((await self.send({'action':'bad'})).status, 400)
        self.assertEqual((await self.send({'action':'chat','question':'hello'})).status, 429)
        self.assertEqual(self.received, [])

    def test_history_byte_cap(self):
        history = [{'role': 'user' if i%2==0 else 'assistant',
                    'content': chr(0x1f600)*1000} for i in range(10)]
        self.assertFalse(valid_history(history))
        self.assertTrue(valid_history([]))

    def test_global_limit_resets(self):
        now = [0]
        limiter = RequestLimiter(1, lambda: now[0])
        self.assertTrue(limiter.allow())
        self.assertFalse(limiter.allow())
        now[0] = 60
        self.assertTrue(limiter.allow())


if __name__ == '__main__':
    unittest.main()
