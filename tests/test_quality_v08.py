import json
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from services.ai_service import ask_ai
from services.prompts import build_prompt, detect_language, dictionary_answer, requested_language


class QualityTests(unittest.TestCase):
    def test_auto_tajik_cyrillic_and_latin(self):
        for text in ('Тағйирёбанда чист?', 'Функсия чист?', 'Funksiya chist?'):
            self.assertEqual(detect_language(text), 'tg')
            self.assertIn('standard Tajik', build_prompt('Teacher', 'auto', 1, text))
        self.assertEqual(detect_language('Что такое variable?'), 'ru')
        self.assertEqual(detect_language('What does len return?'), 'en')
        self.assertEqual(detect_language('x = 5'), 'auto')

    def test_explicit_translation_overrides_preference(self):
        text = 'Фаҳмондан бо забони русӣ чи мешавад?'
        self.assertEqual(requested_language(text), 'ru')
        self.assertIn('requested Russian', build_prompt('Teacher', 'tg', 1, text))
        self.assertEqual(dictionary_answer(text, 'Teacher'), 'объяснять (объяснить)')
        self.assertEqual(dictionary_answer('Fahmondan bo zaboni rusi chi meshavad?', 'Developer'),
                         'объяснять (объяснить)')
        self.assertEqual(dictionary_answer('Қимат бо забони русӣ чӣ мешавад?', 'Teacher'), 'значение')
        self.assertIsNone(dictionary_answer('Мавзӯи номаълум бо забони русӣ чӣ мешавад?', 'Teacher'))
        self.assertIsNone(dictionary_answer(text, 'Quiz'))
        self.assertIsNone(dictionary_answer('Фаҳмондан', 'Teacher'))
        self.assertEqual(requested_language('Переведи слово переменная на английский'), 'en')
        self.assertIsNone(requested_language('Что такое русский язык?'))

    def test_explicit_language_remains_and_code_is_not_read_as_question(self):
        self.assertIn('Answer in Russian', build_prompt('Teacher', 'ru', 1, 'Тағйирёбанда чист?'))
        self.assertIn('Return only JSON', build_prompt('Quiz', 'auto', 1, 'What is a variable?'))
        self.assertEqual(detect_language('Что делает этот код?\n\n# тағйирёбанда'), 'ru')

    def test_auto_benchmark_has_translation_and_tajik_cases(self):
        path = Path(__file__).resolve().parents[1] / 'data' / 'quality_questions.json'
        cases = json.loads(path.read_text(encoding='utf-8'))
        auto = [case for case in cases if case['lang'] == 'auto']
        self.assertTrue(any(case['expected_lang'] == 'tg' for case in auto))
        self.assertTrue(any('Фаҳмондан' in case['question'] and case['expected_lang'] == 'ru'
                            for case in auto))


class QualityEntryPointTests(unittest.IsolatedAsyncioTestCase):
    async def test_dictionary_entry_point_does_not_call_model(self):
        with patch('services.ai_service.request_model', new_callable=AsyncMock) as model:
            result = await ask_ai('Фаҳмондан бо забони русӣ чи мешавад?', 'Teacher', 0,
                                  'auto', remember=False)
            self.assertEqual(result, 'объяснять (объяснить)')
            model.assert_not_awaited()

    async def test_auto_prompt_reaches_model(self):
        with patch('services.ai_service.request_model', new_callable=AsyncMock) as model:
            model.return_value = 'Номест барои нигоҳ доштани қимат.'
            result = await ask_ai('Тағйирёбанда чист?', 'Teacher', 0, 'auto', remember=False)
            self.assertEqual(result, model.return_value)
            data = model.await_args.args[0]
            self.assertIn('standard Tajik', data['messages'][0]['content'])
            self.assertEqual(data['messages'][-1]['content'], 'Тағйирёбанда чист?')


if __name__ == '__main__':
    unittest.main()
