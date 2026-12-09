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
import hashlib
from tools.build_aifc_dataset import build

def test_build(tmp_path):
    m=build(tmp_path); assert m==build(tmp_path)
    ids=set(); prompts=set()
    for split,count in m['counts'].items():
        data=(tmp_path/f'{split}.jsonl').read_bytes()
        assert hashlib.sha256(data).hexdigest()==m['sha256'][split]
        rows=[json.loads(l) for l in data.splitlines()]; assert len(rows)==count>0
        for r in rows:
            assert r['id'] not in ids; ids.add(r['id'])
            assert r['messages'][1]['content'] not in prompts; prompts.add(r['messages'][1]['content'])
            assert r['review_status']=='unreviewed'
            assert [x['role'] for x in r['messages']]==['system','user','assistant']
            facts=json.loads(r['messages'][1]['content'])['facts']
            if facts.get('outcome')=='UNKNOWN': assert 'dứt điểm' in r['messages'][2]['content'] and 'bàn thắng' not in r['messages'][2]['content']
            if r['topic']=='analysis': assert '%' not in r['messages'][2]['content']

def test_heldout_teams(tmp_path):
    build(tmp_path); sets=[]
    for split in ('train','validation','test'):
        sets.append({f['home'] for l in (tmp_path/f'{split}.jsonl').read_text(encoding='utf-8').splitlines() if 'home' in (f:=json.loads(json.loads(l)['messages'][1]['content'])['facts'])})
    assert not sets[0]&sets[1] and not sets[0]&sets[2] and not sets[1]&sets[2]
