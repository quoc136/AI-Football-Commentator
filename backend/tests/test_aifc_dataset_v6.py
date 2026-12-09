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

import pytest
from tools.build_aifc_dataset_v4 import build as v4
from tools.build_aifc_dataset_v5 import build as v5
from tools.build_aifc_dataset_v6 import build, additions

def test_expand(tmp_path):
    a,b,c=[tmp_path/x for x in ('0.4.0','0.5.0','0.6.0')]; v4(a); v5(b,a); m=build(c,b)
    assert m['counts']=={'train':105,'validation':12,'test':12}
    for s in ('validation','test'): assert (b/f'{s}.jsonl').read_bytes()==(c/f'{s}.jsonl').read_bytes()
    with pytest.raises(FileExistsError): build(c,b)

def test_cases():
    for topic,group,f,line in additions():
        if topic=='greeting': assert f['home'] in line and f['away'] in line
        if f.get('paused') or f.get('new_information') is False or f.get('enough_data') is False: assert not line
