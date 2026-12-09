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

import csv,json,pytest
from tools.dataset_release_v6 import target,audit,release
from tools.build_aifc_dataset_v4 import build as v4
from tools.build_aifc_dataset_v5 import build as v5
from tools.build_aifc_dataset_v6 import build as v6

@pytest.fixture
def draft(tmp_path):
    a,b,c=[tmp_path/x for x in ('4','5','6')]; v4(a); v5(b,a); v6(c,b); return c

def test_audit(draft):
    r=audit(draft); assert r['rows']==129 and not r['invalid']

def test_target():
    for raw,facts in [('{}',{}),('{"action":"SKIP","commentary":"x"}',{}),('{"action":"SPEAK","commentary":"x"}',{'paused':True})]:
        with pytest.raises(ValueError): target(raw,facts)

def test_release(draft,tmp_path):
    p=draft/'review.csv'; out=tmp_path/'release'
    with pytest.raises(ValueError): release(draft,p,out,'test')
    with p.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f); rows=list(reader); fields=reader.fieldnames
    for r in rows: r['decision']='approve'
    rows[0]['decision']='reject'
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    m=release(draft,p,out,'test'); assert m['counts']['train']==104
    assert (out/'test.jsonl').read_bytes()==(draft/'test.jsonl').read_bytes()
    with pytest.raises(FileExistsError): release(draft,p,out,'test')
