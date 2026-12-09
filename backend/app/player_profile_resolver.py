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

"""Read-only lookup of registered player positions."""
import json
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parents[1] / 'data' / 'player_profiles.json'

class PlayerProfileResolver:
    def __init__(self, path=DEFAULT_PATH):
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        if data['schema_version'] != 1 or len(data['players']) != data['player_count']:
            raise ValueError('Invalid player profile database')
        self._players = data['players']

    def __len__(self):
        return len(self._players)

    def resolve(self, player_id: int):
        if type(player_id) is not int:
            raise TypeError('player_id must be int')
        profile = self._players.get(str(player_id))
        return dict(profile) if profile is not None else None
