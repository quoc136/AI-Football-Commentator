# ============================================================
# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
#
# Project Creator: Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Licensed under the GNU General Public License,
# version 3 or any later version.
# See LICENSE for details.
# ============================================================

"""Create a separate minimal SingleMatch runtime snapshot; never delete source/user data."""
import argparse
from pathlib import Path
import shutil

# Explicit allowlist for the current CLI, not the legacy FastAPI server.
MODULES = tuple('''active_lineup_manager ball_event_decoder commentary_memory commentary_profile
commentary_scheduler native_audio live_commentary football_knowledge foul_event_decoder full_roster_cache knowledge_provider
lifecycle_stream match_metadata offside_event_decoder outstanding_player pass_statistics
player_match_statistics player_profile_resolver realtime_event_processor realtime_native_reader
set_piece_event_decoder shot_event_decoder single_match substitution_event_decoder unified_event_decoder'''.split())
FILES = tuple('app/'+m+'.py' for m in MODULES) + (
    'app/lifecycle/__init__.py', 'app/lifecycle/engine.py', 'app/lifecycle/models.py',
    'app/pesdb/__init__.py', 'app/pesdb/loader.py', 'app/intelligence/__init__.py',
    'app/intelligence/stadium_resolver.py',)

def stage(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    if output.exists() or output.is_relative_to(source):
        raise ValueError('Choose a new directory outside the source backend')
    for name in FILES:
        if not (source/name).is_file():
            raise FileNotFoundError(name)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Reserve destination exclusively; never overwrite a pre-existing directory.
    output.mkdir()
    try:
        for name in FILES:
            dest = output/'backend'/name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source/name, dest)
        (output/'backend'/'requirements.txt').write_text('pydantic>=2,<3\ngoogle-genai\nsounddevice\n', encoding='utf-8')
        for name in ('config/ai_config.json', 'config/prompts/default.txt'):
            dest = output/'backend'/name
            dest.parent.mkdir(parents=True, exist_ok=True)
            if name.endswith('.json'):
                dest.write_text('{\n  \"model\": \"gemini-4-live\",\n  \"voice\": \"Puck\",\n  \"prompt_file\": \"prompts/default.txt\"\n}\n', encoding='utf-8')
            else: shutil.copyfile(source/name, dest)
        (output/'README.txt').write_text('Development runtime snapshot, not final release. External pesdb/decoded and runtime directories are not bundled. Run from backend: python -m app.single_match --help. Legacy API and training tools intentionally excluded.\n', encoding='utf-8')
    except BaseException:
        # Preserve partial output for diagnosis; never delete arbitrary directories.
        raise
    return len(FILES)

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', required=True, type=Path)
    args=p.parse_args()
    print('Runtime Python files:', stage(Path(__file__).resolve().parents[1], args.output))
