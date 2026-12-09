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
from app.commentary_profile import ProfileStore

def test_crud(tmp_path):
    s=ProfileStore(tmp_path); p=s.load('default'); p['examples'].append('Xin chào!'); s.save('my_blv',p); assert s.load('my_blv')==p
    with pytest.raises(FileExistsError): s.save('my_blv',p)
    p['examples'].clear(); s.save('my_blv',p,replace=True); assert not s.load('my_blv')['examples']; s.delete('my_blv'); assert s.names()==['default']

def test_validation(tmp_path):
    s=ProfileStore(tmp_path); p=s.load('default'); p['intensity']=99
    with pytest.raises(ValueError): s.save('x',p)
    for name in ('../x','default','con'):
        with pytest.raises(ValueError): s.delete(name)
    assert s.load('default')['intensity']==7
