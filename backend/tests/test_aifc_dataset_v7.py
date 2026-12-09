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

import json
from pathlib import Path
import pytest
from tools import build_aifc_dataset_v7 as v7

def test_curated():
    rows=[json.loads(x) for x in Path(v7.__file__).with_name('n1_curated.jsonl').read_text(encoding='utf8').splitlines()]
    assert len(rows)==374
    assert len({v7.dump(dict(topic=r['topic'],facts=r['facts'])) for r in rows})==374
    spoken=[v7.norm(r['commentary']) for r in rows if r['commentary']]
    assert len(spoken)==len(set(spoken))
    for r in rows:
        f=r['facts']
        if f.get('paused') or f.get('stale') or f.get('new_information') is False: assert not r['commentary']
        if f.get('event')=='GOAL' and 'previous_score' in f:
            side=0 if f['beneficiary']==f['home'] else 1
            expected=f['previous_score'].copy(); expected[side]+=1
            assert expected==f['current_score']

def test_build(tmp_path,monkeypatch):
    base=tmp_path/'base';base.mkdir()
    raw={s:b'' for s in v7.EXPECTED}
    raw['train']=(v7.dump({'messages':[{'role':'system','content':'test'},{'role':'user','content':'{}'},{'role':'assistant','content':'{"commentary":""}'}]})+'\n').encode()
    for s,b in raw.items(): (base/f'{s}.jsonl').write_bytes(b)
    monkeypatch.setattr(v7,'EXPECTED',{s:v7.digest(b) for s,b in raw.items()})
    out=tmp_path/'out'; curated=Path(v7.__file__).with_name('n1_curated.jsonl')
    m=v7.build(base,out,curated)
    assert m['counts']=={'train':375,'validation':0,'test':0}
    assert m['status']=='draft_not_training_ready'
    for s in ('validation','test'): assert (out/f'{s}.jsonl').read_bytes()==raw[s]
    with pytest.raises(FileExistsError): v7.build(base,out,curated)
    (base/'test.jsonl').write_bytes(b'changed')
    with pytest.raises(ValueError,match='hash'): v7.build(base,tmp_path/'other',curated)
