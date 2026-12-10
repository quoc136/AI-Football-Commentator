import pytest
from desktop.ai_settings import load, save

def test_defaults(tmp_path):
    d=load(tmp_path/'settings.json'); assert d['language']=='vi' and d['custom_prompt']=='' and d['provider']=='none'

def test_roundtrip(tmp_path):
    p=tmp_path/'settings.json'; d=load(p); d.pop('provider_settings'); d.update(language='en',custom_prompt='Hài hước',model='custom-model',voice='Puck',provider='gemini'); save(p,d); assert load(p)==save(p,d)

def test_invalid_language(tmp_path):
    with pytest.raises(ValueError): save(tmp_path/'settings.json',{'language':'es'})

def test_secret_not_persisted(tmp_path):
    p=tmp_path/'settings.json'; save(p,{'provider':'gemini','provider_settings':{'gemini':{'api_key':'secret','model':'m'}}}); assert 'secret' not in p.read_text(); assert load(p)['model']=='m'
