# SPDX-License-Identifier: GPL-3.0-or-later
"""Desktop preferences only; no network calls or secrets."""
import json
import os
import tempfile
from pathlib import Path

from backend.app.providers.catalog import PROVIDERS, get_provider

DEFAULTS = dict(provider='none', model='', voice='', language='vi', custom_prompt='', endpoint='', provider_settings={})

def validate(data):
    if not isinstance(data, dict): raise ValueError('Expected settings object')
    result = {k: data.get(k,v) for k,v in DEFAULTS.items() if k != 'provider_settings'}
    if any(not isinstance(v,str) for v in result.values()): raise ValueError('Settings must be text')
    if result['language'] not in ('vi','en'): raise ValueError('Unsupported language')
    if not get_provider(result['provider']): result['provider'] = 'none'
    raw = data.get('provider_settings', {})
    if not isinstance(raw,dict): raise ValueError('Invalid provider settings')
    clean = {}
    for spec in PROVIDERS:
        values = raw.get(spec.id, {})
        if not isinstance(values,dict): raise ValueError('Invalid provider values')
        if spec.id == result['provider'] and spec.id not in raw:
            values = {k:result[k] for k in ('model','voice','endpoint')}
        clean[spec.id] = {f.name:values[f.name] for f in spec.fields if not f.secret and isinstance(values.get(f.name),str)}
    result['provider_settings'] = clean
    active = clean.get(result['provider'],{})
    for k in ('model','voice','endpoint'): result[k] = active.get(k,'')
    return result

def load(path):
    path = Path(path)
    return validate(json.loads(path.read_text(encoding='utf-8'))) if path.exists() else validate({})

def save(path, data):
    data = validate(data)
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix='.settings-', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
    return data

def settings_path():
    return Path(os.environ.get('LOCALAPPDATA') or Path.home() / '.config') / 'AIFC' / 'ai_settings.json'
