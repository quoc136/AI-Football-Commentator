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

import json, pytest
from tools.build_aifc_dataset_v4 import build as v4
from tools.build_aifc_dataset_v5 import build, additions

def test_frozen(tmp_path):
    base=tmp_path/'v4'; out=tmp_path/'v5'; m=v4(base); n=build(out,base)
    (out/'review.csv').write_text('user edits')
    with pytest.raises(FileExistsError): build(out,base)
    assert (out/'review.csv').read_text()=='user edits'
    assert n['counts']['train']==m['counts']['train']+len(list(additions()))
    for s in ('validation','test'):
        assert (out/f'{s}.jsonl').read_bytes()==(base/f'{s}.jsonl').read_bytes()
    assert n['status']=='draft_not_training_ready'

def test_corrupt(tmp_path):
    v4(tmp_path); (tmp_path/'test.jsonl').write_text('bad')
    with pytest.raises(ValueError): build(tmp_path/'out',tmp_path)

def test_no_overwrite(tmp_path):
    v4(tmp_path)
    with pytest.raises(ValueError): build(tmp_path,tmp_path)

def test_safety():
    for topic,group,f,line in additions():
        if f.get('paused') or f.get('new_information') is False or f.get('enough_data') is False: assert not line
        if f.get('event')=='GOAL' and f.get('previous_score') is not None:
            b,a=f['previous_score'],f['current_score']; i=0 if f['beneficiary']==f['home'] else 1
            assert a[i]==b[i]+1 and a[1-i]==b[1-i]
        if topic=='greeting': assert f['home'] in line and f['away'] in line
