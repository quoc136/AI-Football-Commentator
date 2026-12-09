# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later
"""Report local prerequisites without opening game files or calling AI."""
from pathlib import Path
from .pesdb.loader import DATABASE_DIR, REQUIRED_FILES
from .player_profile_resolver import DEFAULT_PATH


def report():
    runtime = Path(__file__).resolve().parents[2] / 'runtime'
    return {'missing_database_files': [str(DATABASE_DIR / n) for n in REQUIRED_FILES if not (DATABASE_DIR / n).is_file()],
            'player_profiles_present': DEFAULT_PATH.is_file(),
            'runtime_directory_present': runtime.is_dir(),
            'live_capture_verified': False}


if __name__ == '__main__':
    import json
    print(json.dumps(report(), indent=2))
    print('Missing game data is normal for offline development. See docs/INSTALLATION.md.')
