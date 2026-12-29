import tempfile
import unittest
from pathlib import Path

from services.code_tools import clean_code, syntax_error
from workspace_agent import resolve_target, apply_change, preview


class CodeTests(unittest.TestCase):
    def test_syntax(self):
        self.assertIn('never closed', syntax_error('print("Hello"'))
        self.assertIsNone(syntax_error('print("Hello")'))
        self.assertIsNone(syntax_error('print(undefined_name)'))

    def test_clean_candidate(self):
        self.assertEqual(clean_code('```python\nprint("Hello")\n```'), 'print("Hello")\n')
        with self.assertRaises(ValueError):
            clean_code('print("Hello"')
        with self.assertRaises(ValueError):
            clean_code('')

    def test_workspace_and_backup(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            path = root / 'test.py'
            original = b'print("Hello"'
            path.write_bytes(original)
            self.assertEqual(resolve_target(root, 'test.py'), path)
            self.assertIn('+print("Hello")', preview(original.decode(), 'print("Hello")\n', path.name))
            backup = apply_change(path, original, b'print("Hello")\n')
            self.assertEqual(backup.read_bytes(), original)
            self.assertEqual(path.read_bytes(), b'print("Hello")\n')
            with self.assertRaises(ValueError):
                resolve_target(root, '../outside.py')
            with self.assertRaises(ValueError):
                resolve_target(root, str(path))
            (root / 'config.py').write_text('x = 1')
            with self.assertRaises(ValueError):
                resolve_target(root, 'config.py')
            with self.assertRaises(ValueError):
                apply_change(path, original, b'print("Again")')


if __name__ == '__main__':
    unittest.main()
