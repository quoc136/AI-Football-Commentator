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
try:
    from app.realtime_native_reader import RECORD, RealtimeNativeReader
except ModuleNotFoundError as exc:
    if exc.name != 'app':
        raise
    from realtime_native_reader import RECORD, RealtimeNativeReader

def record(seq):
    return RECORD.pack(seq, 123, *([0]*200))

def test_wait(tmp_path):
    p=tmp_path/'capture.bin'; r=RealtimeNativeReader(p)
    assert r.poll()==b''
    p.write_bytes(record(1)); assert r.poll()==record(1)

def test_append(tmp_path):
    p=tmp_path/'capture.bin'; p.write_bytes(record(1)); r=RealtimeNativeReader(p)
    assert r.poll()==record(1)
    with p.open('ab') as f: f.write(record(2))
    assert r.poll()==record(2); assert r.poll()==b''

def test_partial(tmp_path):
    p=tmp_path/'capture.bin'; p.write_bytes(record(1)+record(2)[:400]); r=RealtimeNativeReader(p)
    assert r.poll()==record(1); assert r.poll()==b''
    with p.open('ab') as f: f.write(record(2)[400:])
    assert r.poll()==record(2)

def test_batch(tmp_path):
    p=tmp_path/'capture.bin'; p.write_bytes(b''.join(record(i) for i in range(1,4)))
    r=RealtimeNativeReader(p,2); assert len(r.poll())==1632; assert r.poll()==record(3)

@pytest.mark.parametrize('seq',[1,3])
def test_gap_or_duplicate(tmp_path,seq):
    p=tmp_path/'capture.bin'; p.write_bytes(record(1)+record(seq)); r=RealtimeNativeReader(p)
    with pytest.raises(ValueError): r.poll()
    assert r.offset==0
    with pytest.raises(RuntimeError): r.poll()

def test_truncate(tmp_path):
    p=tmp_path/'capture.bin'; p.write_bytes(record(1)); r=RealtimeNativeReader(p); r.poll(); p.write_bytes(b'')
    with pytest.raises(RuntimeError): r.poll()

def test_disappear(tmp_path):
    p=tmp_path/'capture.bin'; p.write_bytes(record(1)); r=RealtimeNativeReader(p); r.poll(); p.unlink()
    with pytest.raises(RuntimeError): r.poll()

def test_replace(tmp_path):
    p=tmp_path/'capture.bin'; p.write_bytes(record(1)); r=RealtimeNativeReader(p); r.poll()
    q=tmp_path/'new.bin'; q.write_bytes(record(1)); q.replace(p)
    with pytest.raises(RuntimeError): r.poll()
