import tempfile
import unittest
from pathlib import Path

from services.large_files import select_part, part_request
from services.project_tools import inventory, read_selected


class Version03Tests(unittest.TestCase):
    def test_parts(self):
        self.assertEqual(select_part('abcdef', 2, size=3), ('def', 2))
        self.assertEqual(part_request('/part 3 объясни'), (3, 'объясни'))
        self.assertEqual(part_request('проверь'), (1, 'проверь'))
        with self.assertRaises(ValueError):
            select_part('abc', 3, size=2)

    def test_project(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'main.py').write_text('from math_utils import add\nprint(add(1, 2))')
            (root / 'math_utils.py').write_text('def add(a, b):\n    return a + b')
            (root / 'artifact.bin').write_bytes(b'x' * 100)
            (root / 'config.py').write_text('SETTING = 1')
            (root / 'node_modules').mkdir()
            (root / 'node_modules' / 'index.js').write_text('Hello')
            (root / 'large.py').write_bytes(b'#' * 200)
            files, skipped, limited = inventory(root, max_bytes=100)
            self.assertEqual([name for name, size in files], ['main.py', 'math_utils.py'])
            self.assertGreaterEqual(skipped, 4)
            self.assertFalse(limited)
            result = read_selected(root, ['main.py', 'math_utils.py'])
            self.assertIn('from math_utils import add', result[0][1])
            self.assertIn('def add', result[1][1])
            with self.assertRaises(ValueError):
                read_selected(root, ['../other.py'])
            with self.assertRaises(ValueError):
                read_selected(root, ['config.py'])
            with self.assertRaises(ValueError):
                read_selected(root, ['main.py', 'math_utils.py'], total_limit=10)


if __name__ == '__main__':
    unittest.main()
