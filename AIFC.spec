# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
from PyInstaller.utils.hooks import collect_all
root = Path(SPECPATH)
datas = [(str(root / 'backend/config/prompts/default.txt'), 'backend/config/prompts')]
binaries = []
hiddenimports = ['app.demo', 'app.environment_check', 'psutil', 'sounddevice', '_sounddevice']
for package in ('google.genai', 'sounddevice'):
    d, b, h = collect_all(package)
    datas += d; binaries += b; hiddenimports += h
# sounddevice wheels ship PortAudio in this separate package.
d, b, h = collect_all('_sounddevice_data')
datas += d; binaries += b; hiddenimports += h
a = Analysis([str(root / 'desktop_entry.py')], pathex=[str(root), str(root / 'backend')], binaries=binaries, datas=datas, hiddenimports=hiddenimports, excludes=[], noarchive=False)
pyz = PYZ(a.pure)
# Console enabled for beta diagnostics and subprocess stdout.
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='AIFC', console=True, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='AIFC')
