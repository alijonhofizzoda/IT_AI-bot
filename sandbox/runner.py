"""Этот файл запускается ТОЛЬКО внутри изолированного Docker-контейнера."""
import json
import subprocess
import sys
from pathlib import Path


def main():
    data = json.loads(sys.stdin.read(20000))
    code, input_text = data['code'], data['input']
    if len(code.encode('utf-8')) > 8000 or len(input_text.encode('utf-8')) > 4000:
        print(json.dumps({'ok': False, 'error': 'Размер превышен'}))
        return
    path = Path('/tmp/student.py')
    path.write_text(code, encoding='utf-8')
    try:
        result = subprocess.run(
            [sys.executable, '-I', '-B', str(path)],
            input=input_text, text=True, capture_output=True, timeout=2,
            cwd='/tmp', env={'PATH': '/usr/local/bin:/usr/bin:/bin'}
        )
        output = result.stdout
        if len(output.encode('utf-8')) > 12000:
            print(json.dumps({'ok': False, 'error': 'Слишком большой вывод'}))
            return
        print(json.dumps({'ok': result.returncode == 0, 'output': output,
                          'error': result.stderr[:1000]}, ensure_ascii=False))
    except subprocess.TimeoutExpired:
        print(json.dumps({'ok': False, 'error': 'Лимит времени'}))


if __name__ == '__main__':
    if not Path('/.dockerenv').exists():
        raise SystemExit('Не запускайте runner.py на компьютере напрямую.')
    main()
