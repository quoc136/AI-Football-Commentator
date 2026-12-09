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

"""Run from backend: python -m tools.check_knowledge_live (no game needed)."""
import json
from urllib.error import HTTPError
from app.knowledge_provider import KnowledgeProvider

if __name__ == '__main__':
    provider = KnowledgeProvider()
    for kind,name,pos in [('player','H. Kane','CF'),('player','C. Ronaldo','CF'),('player','Lionel Messi','RWF'),('player','Manuel Neuer','GK'),('team','FC Barcelona',''),('stadium','Camp Nou','')]:
        try:
            result=provider(kind,name,position=pos)
            print(json.dumps({'query':name,'result':result},ensure_ascii=True))
        except Exception as exc:
            print(json.dumps({'query':name,'error':str(exc),'endpoint':getattr(exc,'url',None),'retry_after':(getattr(exc,'headers',None) or {}).get('Retry-After')},ensure_ascii=True))
            if isinstance(exc, HTTPError) and exc.code == 429: break
