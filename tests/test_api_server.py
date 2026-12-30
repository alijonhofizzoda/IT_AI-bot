import tempfile
import unittest
from pathlib import Path

from aiohttp.test_utils import TestClient, TestServer
from api_server import create_app
from services.api_keys import ClientRegistry


class RegistryTests(unittest.TestCase):
    def test_keys_and_revocation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'keys.sqlite3'
            reg = ClientRegistry(path)
            number, key = reg.create('student')
            digest = reg.authenticate(key)
            self.assertIsNotNone(digest)
            self.assertNotEqual(digest, key)
            self.assertNotIn(key.encode(), path.read_bytes())
            self.assertEqual(reg.list_clients(), [(number, 'student', 1)])
            self.assertTrue(reg.revoke(number))
            self.assertIsNone(ClientRegistry(path).authenticate(key))
            self.assertFalse(reg.revoke(number))

    def test_limits_persist_and_are_independent(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'keys.sqlite3'
            now = [120]
            reg = ClientRegistry(path, 2, 3, lambda: now[0])
            a = reg.authenticate(reg.create('a')[1])
            b = reg.authenticate(reg.create('b')[1])
            self.assertEqual(reg.reserve(a), (True, 0))
            self.assertEqual(reg.reserve(a), (True, 0))
            reg = ClientRegistry(path, 2, 3, lambda: now[0])
            self.assertEqual(reg.reserve(a), (False, 60))
            self.assertEqual(reg.reserve(b), (True, 0))
            now[0] = 180
            self.assertEqual(reg.reserve(a), (True, 0))
            self.assertFalse(reg.reserve(a)[0])
            now[0] = 86400
            self.assertEqual(reg.reserve(a), (True, 0))


class APITests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.reg = ClientRegistry(Path(self.folder.name) / 'keys.sqlite3', 2, 3)
        self.id, self.key = self.reg.create('test')
        self.owner = 'o' * 40
        self.calls = 0

        async def model(action, code, language, question):
            self.calls += 1
            return 'test answer'

        self.client = TestClient(TestServer(create_app(self.owner, model, self.reg)))
        await self.client.start_server()

    async def asyncTearDown(self):
        await self.client.close()
        self.folder.cleanup()

    async def send(self, key, data=None):
        return await self.client.post('/api/chat',
            headers={'Authorization': 'Bearer ' + key},
            json=data if data is not None else {'action': 'explain', 'code': 'print(5)'})

    async def test_auth_validation_and_rate_limit(self):
        self.assertEqual((await self.send('invalid')).status, 401)
        self.assertEqual((await self.send(self.key, {'action': 'bad'})).status, 400)
        self.assertEqual((await self.send(self.key, {'action': 'explain', 'code': 'x'*8001})).status, 413)
        response = await self.send(self.key)
        self.assertEqual(response.status, 200)
        self.assertEqual((await response.json())['answer'], 'test answer')
        self.assertEqual((await self.send(self.key)).status, 200)
        response = await self.send(self.key)
        self.assertEqual(response.status, 429)
        self.assertIn('Retry-After', response.headers)
        self.assertEqual((await self.send(self.owner)).status, 200)
        self.assertEqual(self.calls, 3)

    async def test_revoked_client_cannot_call(self):
        self.reg.revoke(self.id)
        self.assertEqual((await self.send(self.key)).status, 401)
        self.assertEqual(self.calls, 0)

    async def test_health_no_secrets(self):
        response = await self.client.get('/health')
        self.assertEqual(response.status, 200)
        self.assertEqual(await response.json(), {'status': 'ok'})


if __name__ == '__main__':
    unittest.main()
