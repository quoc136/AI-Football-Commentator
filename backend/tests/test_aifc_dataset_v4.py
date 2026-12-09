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

import hashlib, json
from tools.build_aifc_dataset_v4 import build, additions
from tools.build_aifc_dataset_v3 import scenarios

def test_build(tmp_path):
    m=build(tmp_path); assert m==build(tmp_path)
    assert m['status']=='draft_not_training_ready'
    assert sum(m['counts'].values())==len(list(scenarios()))+len(list(additions()))
    ids=set(); groups={}
    for split in m['counts']:
        data=(tmp_path/f'{split}.jsonl').read_bytes(); assert hashlib.sha256(data).hexdigest()==m['sha256'][split]
        for line in data.splitlines():
            r=json.loads(line); assert r['id'] not in ids; ids.add(r['id']); assert groups.setdefault(r['group'],split)==split
            assert r['review_status']=='unreviewed'
            a=json.loads(r['messages'][2]['content']); assert (a['action']=='SPEAK')==bool(a['commentary'])

def test_goals():
    for _,_,_,f,_ in additions():
        if f.get('event')=='GOAL':
            b,a=f['previous_score'],f['current_score']; i=0 if f['beneficiary']==f['home'] else 1
            assert a[i]==b[i]+1 and a[1-i]==b[1-i]
            if f.get('score_history'):
                h=f['score_history']; assert h[-2:]==[b,a]
                assert all(sum(y)-sum(x)==1 and all(v>=u for u,v in zip(x,y)) for x,y in zip(h,h[1:]))

def test_openings_and_skips():
    rows=list(additions()); greetings=[(f,t) for _,_,topic,f,t in rows if topic=='greeting' and t]
    assert len(greetings)>=8
    assert all(f['home'] in t and f['away'] in t for f,t in greetings)
    assert len({f['style'] for f,t in greetings})>=5
    assert all(not t for _,_,_,f,t in rows if f.get('greeting_delivered') or f.get('confirmed') is False or f.get('new_information') is False)

def test_unknown_shot():
    for _,_,_,f,t in additions():
        if f.get('event')=='SHOT_UNKNOWN':
            assert not any(x in t.lower() for x in ('vào lưới','cột dọc','xà ngang','cứu thua','ra ngoài'))
