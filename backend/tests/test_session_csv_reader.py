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
from app.session_csv_reader import HEADER, SessionCSVReader, replay
from app.realtime_native_reader import RECORD

def row(s=1,c=0,e=0,r='matchsetup',h=127,a=108):
    return f'{s},common\\script\\flow\\match\\{r}.json,{c},{e},0,0,0,{h},{a},{s}.0\n'

def test_partial_and_bounded(tmp_path):
    p=tmp_path/'x_session.csv'; reader=SessionCSVReader(p,1)
    assert reader.poll()==[]
    p.write_text(HEADER+'\n'+row()[:-1]); assert reader.poll()==[]
    with p.open('a') as f: f.write('\n'+row(2,3,2))
    assert reader.poll()[0].sequence==1
    assert reader.poll()[0].boundary==4
    assert reader.poll()==[]

@pytest.mark.parametrize('bad',[row(2),row(1,1,2),row().replace(',0,0,0,127',',1,0,0,127'),row().replace('1.0','nan')])
def test_invalid(tmp_path,bad):
    p=tmp_path/'x_session.csv'; p.write_text(HEADER+'\n'+bad); r=SessionCSVReader(p)
    with pytest.raises(ValueError): r.poll()
    with pytest.raises(RuntimeError): r.poll()

def test_regression(tmp_path):
    p=tmp_path/'x_session.csv'; p.write_text(HEADER+'\n'+row(1,3,3)+row(2,2,2))
    with pytest.raises(ValueError): SessionCSVReader(p).poll()

def test_truncate(tmp_path):
    p=tmp_path/'x_session.csv'; p.write_text(HEADER+'\n'+row()); r=SessionCSVReader(p); r.poll(); p.write_text('')
    with pytest.raises(RuntimeError): r.poll()

def test_replay_same_teams(tmp_path):
    p=tmp_path/'x_session.csv'; p.write_text(HEADER+'\n'+row()+row(2,1,1,'matchdiscontinue')+row(3,1,1)+row(4,2,2,'matchdiscontinue')+'5,common\\script\\flow\\procexit.json,2,2,0,0,0,,,5.0\n')
    (tmp_path/'x.bin').write_bytes(b''.join(RECORD.pack(i,0,*([0]*200)) for i in (1,2)))
    a,b=replay(p); assert a[0]!=b[0]; assert a[1:]==(127,108,1,2); assert b[1:]==(127,108,2,3)
