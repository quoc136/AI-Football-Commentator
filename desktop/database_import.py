# SPDX-License-Identifier: GPL-3.0-or-later
import json
import shutil
from pathlib import Path
from app.pesdb.loader import REQUIRED_FILES

def import_database(source, target):
    source, target = Path(source), Path(target)
    missing = [n for n in REQUIRED_FILES if not (source/n).is_file() or not (source/n).stat().st_size]
    if missing: raise ValueError('Missing or empty files: ' + ', '.join(missing))
    target.mkdir(parents=True, exist_ok=True)
    for file in source.glob('*.raw'):
        dest = target/file.name
        if file.resolve() != dest.resolve(): shutil.copy2(file,dest)

def import_profiles(source, target):
    source, target = Path(source), Path(target)
    data = json.loads(source.read_text(encoding='utf-8-sig'))
    if not isinstance(data,(dict,list)) or not data: raise ValueError('Empty or invalid player profiles')
    target.parent.mkdir(parents=True,exist_ok=True)
    if source.resolve() != target.resolve(): shutil.copy2(source,target)
