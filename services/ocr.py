"""OCR на Windows. Изображение временно сохраняется только для распознавания."""
import asyncio
import os
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path

from PIL import Image


def _recognize(raw):
    if os.name!='nt':
        raise ValueError('OCR пока настроен только на Windows.')
    if len(raw)>2_000_000:
        raise ValueError('Фото больше 2 МБ.')
    with Image.open(BytesIO(raw)) as img:
        if img.width*img.height>12_000_000:
            raise ValueError('Слишком большое разрешение.')
        img.thumbnail((2400,2400))
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'screenshot.png'
            img.convert('RGB').save(path)
            result=subprocess.run(
                ['powershell.exe','-NoProfile','-File',str(Path(__file__).with_name('windows_ocr.ps1')),
                 '-ImagePath',str(path)],
                capture_output=True,timeout=25,encoding='utf-8',errors='replace',
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)
            )
            if result.returncode or not result.stdout.strip():
                raise ValueError('Windows OCR не распознал текст или язык недоступен.')
            return result.stdout.strip()


async def recognize(raw):
    return await asyncio.to_thread(_recognize,raw)
