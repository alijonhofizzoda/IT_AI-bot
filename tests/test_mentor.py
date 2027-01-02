import unittest
from io import BytesIO
from zipfile import ZipFile
from services.formatting import text_parts
from services.privacy import contains_secret
from services.zip_project import inspect_zip
from services.prompts import build_prompt
from services.schemas import StudyPlan, QuizSet


class MentorTests(unittest.TestCase):
    def test_long_text(self):
        text='a'*4000+'😀'*3000
        parts=list(text_parts(text))
        self.assertEqual(''.join(parts),text)
        self.assertTrue(all(len(p.encode('utf-16-le'))//2<=3800 for p in parts))

    def test_hint_steps(self):
        self.assertIn('guiding question',build_prompt('Hint','ru',1))
        self.assertIn('full solution',build_prompt('Hint','ru',4))

    def test_secret_warning(self):
        self.assertTrue(contains_secret('BOT_TOKEN="1234567890:abcdefghijklmnopqrstuvwxyz1234567890"'))
        self.assertFalse(contains_secret('print(5)'))

    def test_zip_without_extraction(self):
        data=BytesIO()
        with ZipFile(data,'w') as z:
            z.writestr('main.py','print(5)')
            z.writestr('../escape.py','not read')
            z.writestr('.env','PRIVATE=sample')
            z.writestr('config.py','not read')
        names,files=inspect_zip(data.getvalue())
        self.assertEqual(names,['main.py'])
        self.assertEqual(files,[('main.py','print(5)')])

    def test_plan_and_quiz_schema(self):
        plan=StudyPlan.model_validate({'weeks':[{'title':'Python','practice':'Loops','project':'Bot'}]})
        self.assertEqual(len(plan.weeks),1)
        with self.assertRaises(ValueError):
            QuizSet.model_validate({'questions':[]})


class AsyncMentorTests(unittest.IsolatedAsyncioTestCase):
    async def test_stream_is_assembled(self):
        from services.streaming import collect_stream
        class Response:
            async def lines(self):
                yield b'{"message":{"content":"Hello"},"done":false}\n'
                yield b'{"message":{"content":" world"},"done":true}\n'
            @property
            def content(self):
                return self.lines()
        seen=[]
        async def notify(text): seen.append(text)
        self.assertEqual(await collect_stream(Response(),notify),'Hello world')
        self.assertTrue(seen)

    async def test_sandbox_disabled_by_default(self):
        from unittest.mock import patch
        from services.sandbox_runner import check_case
        with patch.dict('os.environ',{'ITAI_SANDBOX_READY':'0'}):
            result=await check_case('print(5)','','5')
        self.assertEqual(result['status'],'disabled')

    async def test_language_button_updates_user(self):
        from types import SimpleNamespace
        from unittest.mock import AsyncMock, patch
        from handlers import start
        uid = 987654321
        message = SimpleNamespace(from_user=SimpleNamespace(id=uid, language_code='ru'),
                                  text=next(key for key, value in start.choices.items() if value == 'en'),
                                  answer=AsyncMock())
        try:
            with patch.object(start.db, 'pool', None):
                await start.set_language_handler(message)
                self.assertEqual(start.languages[uid], 'en')
                message.answer.assert_awaited_once()
        finally:
            start.languages.pop(uid, None)

if __name__=='__main__':
    unittest.main()
