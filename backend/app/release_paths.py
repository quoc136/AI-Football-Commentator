# SPDX-License-Identifier: GPL-3.0-or-later
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parents[2]
RESOURCE_ROOT = Path(getattr(sys, '_MEIPASS', PROJECT_ROOT))
USER_ROOT = Path(os.environ.get('LOCALAPPDATA') or Path.home() / '.config') / 'AIFC'
