"""Обзор ZIP только в памяти. Никакие файлы не извлекаются и не запускаются."""
from io import BytesIO
from pathlib import PurePosixPath
from zipfile import ZipFile
import stat
from services.privacy import contains_secret

MAX_ZIP_BYTES = 2_000_000
SUFFIXES = {'.py', '.js', '.html', '.css', '.sql'}
PROTECTED = ('config','secret','credential','password','token','settings')


def inspect_zip(raw):
    if len(raw)>MAX_ZIP_BYTES:
        raise ValueError('ZIP слишком большой (2 МБ).')
    with ZipFile(BytesIO(raw)) as z:
        entries=z.infolist()
        if len(entries)>100 or sum(i.file_size for i in entries)>2_000_000:
            raise ValueError('Слишком большой распакованный проект.')
        structure=[]
        selected=[]
        used=0
        for info in entries:
            path=PurePosixPath(info.filename.replace('\\','/'))
            if (info.is_dir() or path.is_absolute() or any(p=='..' or p.startswith('.') or ':' in p for p in path.parts)
                or stat.S_ISLNK(info.external_attr >> 16) or info.flag_bits & 1
                or any(x in path.stem.lower() for x in PROTECTED)):
                continue
            if path.suffix.lower() not in SUFFIXES:
                continue
            structure.append(str(path)[:150])
            if len(selected)>=3 or info.file_size>8000 or used+info.file_size>12000:
                continue
            with z.open(info) as f:
                data=f.read(8001)
            if len(data)>8000 or used+len(data)>12000:
                continue
            try:
                code=data.decode('utf-8-sig')
            except UnicodeError:
                continue
            if contains_secret(code):
                continue
            selected.append((str(path),code))
            used+=len(data)
        return structure,selected
