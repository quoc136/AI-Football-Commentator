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

"""Append a curated draft batch to the reviewed v6 baseline, offline."""
import argparse, hashlib, json, re
from pathlib import Path
from collections import Counter

def digest(b): return hashlib.sha256(b).hexdigest()
def dump(o): return json.dumps(o, ensure_ascii=False, sort_keys=True)
def norm(s): return re.sub(r'\W+', ' ', s.casefold()).strip()
EXPECTED={'train':'e7def2578c32fce74e5b038d081e524a9bd8bbac6c9a0b43b0de3e07d9496fe3','validation':'c82c66dec9bf887a7aef366115c64f9485244689051e5464d9a6797c811585f3','test':'806fb01e38e730958024d6ddf393e97b27df28e0c3d72b697413ed4f2347a8a2'}
def build(base,out,curated):
    base,out=Path(base),Path(out)
    if out.exists(): raise FileExistsError(out)
    raw={s:(base/f'{s}.jsonl').read_bytes() for s in EXPECTED}
    if {s:digest(b) for s,b in raw.items()}!=EXPECTED: raise ValueError('baseline hash mismatch')
    prompts=set(); lines=set(); system=None
    for b in raw.values():
        for line in b.decode().splitlines():
            m=json.loads(line)['messages']; system=m[0]['content']; prompts.add(dump(json.loads(m[1]['content'])))
            c=json.loads(m[2]['content'])['commentary']
            if c: lines.add(norm(c))
    added=[]; topics=Counter()
    for line in Path(curated).read_text(encoding='utf8').splitlines():
        r=json.loads(line); f=r['facts']; c=r['commentary']; p=dump(dict(topic=r['topic'],facts=f))
        if p in prompts or (c and norm(c) in lines): raise ValueError('duplicate sample')
        if c and (f.get('paused') is True or f.get('new_information') is False or f.get('stale') is True): raise ValueError('must skip')
        prompts.add(p)
        if c: lines.add(norm(c))
        topics[r['topic']]+=1
        added.append(dict(messages=[dict(role='system',content=system),dict(role='user',content=p),dict(role='assistant',content=dump(dict(action='SPEAK' if c else 'SKIP',commentary=c)))]))
    if len(added)!=374: raise ValueError('expected 374 new samples')
    raw['train']+= ''.join(dump(r)+'\n' for r in added).encode()
    manifest=dict(version='0.7.0',status='draft_not_training_ready',added=len(added),counts={s:len(b.splitlines()) for s,b in raw.items()},sha256={s:digest(b) for s,b in raw.items()},new_topics=dict(topics))
    out.mkdir(parents=True,exist_ok=False)
    for s,b in raw.items(): (out/f'{s}.jsonl').write_bytes(b)
    (out/'manifest.json').write_text(dump(manifest),encoding='utf8')
    return manifest
if __name__=='__main__':
    p=argparse.ArgumentParser(); root=Path(__file__).resolve().parents[1]/'data/aifc_dataset'; p.add_argument('--baseline',type=Path,default=root/'0.6.0_reviewed'); p.add_argument('--output',type=Path,default=root/'0.7.0'); a=p.parse_args(); print(json.dumps(build(a.baseline,a.output,Path(__file__).with_name('n1_curated.jsonl')),ensure_ascii=False,indent=2))
