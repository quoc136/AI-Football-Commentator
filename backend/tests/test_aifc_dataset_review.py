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

import csv
import pytest
from tools.build_aifc_dataset_v2 import build
from tools.aifc_dataset_review import audit,export,release,load,flags

def test_audit(tmp_path):
    root=tmp_path/'data'; build(root); a=audit(root); assert a['rows']==756; assert a['flags']['missing_previous_score']==72; assert a['shared_schema_patterns']>0

def test_tamper(tmp_path):
    build(tmp_path); p=tmp_path/'train.jsonl'; p.write_bytes(p.read_bytes()+b'\n');
    with pytest.raises(ValueError,match='checksum'): load(tmp_path)

def test_review_gate(tmp_path):
    root=tmp_path/'data'; build(root); p=tmp_path/'review.csv'; export(root,p)
    with pytest.raises(ValueError,match='explicit'): release(root,p,tmp_path/'out')
    with p.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    for r in rows: r['decision']='approve'; r['reviewer']='test fixture'
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    assert release(root,p,tmp_path/'out')['counts']['train']==504

def test_flags():
    import json
    r={'messages':[{}, {'content':json.dumps({'facts':{'outcome':'UNKNOWN'}})}, {'content':'Vào rồi!'}]}; assert 'unknown_shot_outcome' in flags(r)
