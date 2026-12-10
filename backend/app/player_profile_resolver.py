"""Read-only lookup of registered player positions."""
import json
from pathlib import Path

from .release_paths import PROJECT_ROOT
DEFAULT_PATH = PROJECT_ROOT / 'backend' / 'data' / 'player_profiles.json'

class PlayerProfileResolver:
    def __init__(self, path=DEFAULT_PATH):
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(f'Local player profiles missing: {path}. See docs/INSTALLATION.md; use python -m app.demo for offline development.')
        data = json.loads(path.read_text(encoding='utf-8'))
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
