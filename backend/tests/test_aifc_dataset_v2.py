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
from tools.build_aifc_dataset_v2 import build, review_export

def test_reproducible(tmp_path):
    m=build(tmp_path); assert m==build(tmp_path); assert sum(m['counts'].values())==756
    assert m['status']=='draft_not_training_ready'

def test_integrity(tmp_path):
    m=build(tmp_path); ids=set(); groups=set()
    for s in m['counts']:
        data=(tmp_path/f'{s}.jsonl').read_bytes(); assert hashlib.sha256(data).hexdigest()==m['sha256'][s]
        local=set()
        for l in data.splitlines():
            r=json.loads(l); assert r['id'] not in ids; ids.add(r['id']); local.add(r['group']); assert r['review_status']=='unreviewed'
            facts=json.loads(r['messages'][1]['content'])['facts']; text=r['messages'][2]['content']
            if facts.get('outcome')=='UNKNOWN': assert not any(x in text for x in ('bàn thắng','cột dọc','ra ngoài'))
            if r['topic']=='analysis': assert '%' not in text
        assert not groups&local; groups.update(local)

def test_review(tmp_path):
    build(tmp_path); review_export(tmp_path,tmp_path/'review.csv'); assert (tmp_path/'review.csv').read_text(encoding='utf-8-sig').startswith('id,split,topic')
