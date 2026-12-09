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

from pathlib import Path
import pytest
from app.realtime_event_processor import RealtimeEventProcessor, RECORD
from app.shot_event_decoder import decode_shot_events
from tools.stage_runtime import stage, FILES

def row(seq, kind, start, end, **fields):
    a=[0]*200; a[0]=kind; a[1]=start; a[2]=end; a[4]=1
    for k,v in fields.items(): a[int(k[1:])]=v
    return RECORD.pack(seq,1,*a)

def test_touch_window_inclusive_and_native_order():
    data=row(1,7,20,20,a6=1,a7=3,a5=13)+row(2,7,10,10,a6=1,a7=4,a5=13)+row(3,23,10,20,a7=0,a8=2)+row(4,7,15,15,a6=1,a7=5,a5=13)
    event=decode_shot_events(data,{(1,3)})['events'][0]
    assert event['contact_sequences']==[1,2]
    assert event['event_type']=='SHOT_SAVED'

def test_header_validation_rollback():
    p=RealtimeEventProcessor(); p.feed(row(1,0,0,0))
    with pytest.raises(ValueError): p.feed(row(3,24,0,0))
    p.feed(row(2,24,0,0)); assert p.pass_statistics()['total_passes']==1

def test_stage_isolated(tmp_path):
    root=Path(__file__).resolve().parents[1]; out=tmp_path/'stage'
    assert stage(root,out)==len(FILES)
    assert (out/'backend/app/commentary_profile.py').is_file()
    assert not (out/'backend/tests').exists()
    assert not (out/'backend/data').exists()
    with pytest.raises(ValueError): stage(root,out)
