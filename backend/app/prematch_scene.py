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

"""Experimental V365 trace gate; never use elapsed loading time."""
import json
class PrematchScene:
    def __init__(self, root):
        self.path=root/'prematch_discovery.jsonl'
        self.key=None; self.ready=False; self.mid=None
    def check(self, mid):
        if mid != self.mid:
            self.mid=mid; self.key=None; self.ready=False
        if self.ready: return True
        try:
            st=self.path.stat(); key=(mid,st.st_size,st.st_mtime_ns)
            if key==self.key: return self.ready
            self.key=key
            if st.st_size>8_000_000: return False
            data=self.path.read_bytes()
            rows=[json.loads(x) for x in data.split(b"\n")[:-1] if x.strip()]
            if not rows or rows[0].get('kind')!='MATCH_SETUP' or rows[0].get('value')!=mid: return False
            types=set(); chant=False
            for r in rows:
                if r.get('kind')=='CLOCK_RUNNING': return False
                if r.get('kind')=='NATIVE':
                    if r.get('start_tick',0)>0 or r.get('end_tick',0)>0: return False
                    if r.get('phase')==0 and r.get('field_0x24') in (65584, 65585): types.add(r.get('type'))
                if r.get('kind') in ('RESOURCE','RESOURCE_READ') and str(r.get('value','')).lower().endswith('chant_base.awb'): chant=True
            self.ready={47,48}<=types and chant
            return self.ready
        except (OSError,ValueError): return False
