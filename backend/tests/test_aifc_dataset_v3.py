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

import json, hashlib
from tools.build_aifc_dataset_v3 import build, scenarios

def test_integrity(tmp_path):
    m=build(tmp_path); ids=set(); groups=set()
    for split,count in m['counts'].items():
        b=(tmp_path/f'{split}.jsonl').read_bytes(); assert hashlib.sha256(b).hexdigest()==m['sha256'][split]
        rows=[json.loads(x) for x in b.splitlines()]; assert len(rows)==count
        for r in rows:
            assert r['id'] not in ids and r['group'] not in groups
            ids.add(r['id']); groups.add(r['group']); t=json.loads(r['messages'][2]['content']); assert (t['action']=='SKIP') == (not t['commentary']); assert r['review_status']=='unreviewed'
    assert m==build(tmp_path)

def test_goal_scores():
    for _,_,_,f,t in scenarios():
        if f.get('event') in ('GOAL','OWN_GOAL'):
            d=[b-a for a,b in zip(f['previous_score'],f['current_score'])]; assert d in ([1,0],[0,1]); assert f['beneficiary']==f['home' if d[0] else 'away']

def test_skip_cases():
    rows={g:t for _,g,_,_,t in scenarios()}
    for g in ('repeat','insufficient','unconfirmed_sub','knowledge_missing'): assert rows[g]==''
    assert rows['new_milestone']

def test_unknown():
    for _,_,_,f,t in scenarios():
        if f.get('event')=='SHOT_UNKNOWN': assert not any(x in t.lower() for x in ('vào lưới','cột dọc','xà ngang','ra ngoài','cứu thua'))
