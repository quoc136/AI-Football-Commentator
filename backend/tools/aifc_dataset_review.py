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

"""Offline review and release gate; never auto-approve synthetic examples."""
import argparse,csv,hashlib,json,re,unicodedata
from collections import Counter
from pathlib import Path
SPLITS=('train','validation','test')
def norm(s): return ' '.join(unicodedata.normalize('NFC',s).casefold().split())
def load(root):
    root=Path(root); m=json.loads((root/'manifest.json').read_text(encoding='utf8')); rows={}; groups={}; prompts={}
    for split in SPLITS:
        b=(root/f'{split}.jsonl').read_bytes()
        if hashlib.sha256(b).hexdigest()!=m['sha256'][split]: raise ValueError('checksum mismatch: '+split)
        items=[json.loads(x) for x in b.decode().splitlines() if x.strip()]
        if len(items)!=m['counts'][split]: raise ValueError('count mismatch')
        for r in items:
            msg=r['messages']; p=msg[1]['content']; key=r['id']; group=r.get('group',key)
            if [x['role'] for x in msg]!=['system','user','assistant'] or key!=hashlib.sha256(p.encode()).hexdigest(): raise ValueError('invalid row')
            if key in rows or norm(p) in prompts: raise ValueError('duplicate prompt')
            if group in groups and groups[group]!=split: raise ValueError('group leakage')
            groups[group]=split; prompts[norm(p)]=split; rows[key]=(split,r)
    return rows

def flags(r):
    f=json.loads(r['messages'][1]['content'])['facts']; t=norm(r['messages'][2]['content']); out=[]
    if not t: out.append('empty')
    if f.get('possession') is None and re.search(r'\d+\s*%',t): out.append('unsupported_percentage')
    if f.get('outcome')=='UNKNOWN' and any(x in t for x in ('vào rồi','trúng cột','cứu thua','ra ngoài','ghi bàn','xà ngang')): out.append('unknown_shot_outcome')
    if f.get('recent_commentary'): out.append('check_repetition')
    if f.get('event')=='GOAL' and 'previous_score' not in f: out.append('missing_previous_score')
    return out

def audit(root):
    rows=load(root); c=Counter(); shapes={}
    for split,r in rows.values():
        c.update(flags(r)); p=json.loads(r['messages'][1]['content']); shape=(r['topic'],tuple(sorted(p['facts'])),p['facts'].get('event'),p['facts'].get('outcome')); shapes.setdefault(shape,set()).add(split)
    return dict(rows=len(rows),flags=dict(c),shared_schema_patterns=sum(len(s)>1 for s in shapes.values()),status='manual_review_required')

def export(root,path):
    path=Path(path)
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f); w.writerow(['id','split','topic','facts','commentary','flags','decision','corrected_commentary','reviewer'])
        for key,(split,r) in load(root).items(): w.writerow([key,split,r['topic'],r['messages'][1]['content'],r['messages'][2]['content'],';'.join(flags(r)),'','',''])

def release(root,review,out):
    rows=load(root); accepted={s:[] for s in SPLITS}; seen=set()
    with open(review,encoding='utf-8-sig',newline='') as f:
        for d in csv.DictReader(f):
            key=d['id']; decision=d['decision'].strip().lower()
            if key not in rows or key in seen: raise ValueError('unknown or duplicate review ID')
            seen.add(key); split,r=rows[key]
            if d['facts']!=r['messages'][1]['content'] or d['commentary']!=r['messages'][2]['content'] or d['split']!=split: raise ValueError('review source mismatch')
            if decision not in ('approve','reject','edit') or not d['reviewer'].strip(): raise ValueError('every row needs explicit decision and reviewer')
            if decision=='reject': continue
            if decision=='edit':
                if not d['corrected_commentary'].strip(): raise ValueError('missing correction')
                r['messages'][2]['content']=d['corrected_commentary'].strip()
            if set(flags(r))-{'check_repetition','missing_previous_score'}: raise ValueError('hard flag remains: '+key)
            r['review_status']='approved'; r['reviewer']=d['reviewer']; accepted[split].append(r)
    if seen!=set(rows) or not all(accepted.values()): raise ValueError('incomplete review or empty split')
    out=Path(out); out.mkdir(parents=True,exist_ok=False); m={'status':'reviewed_candidate_not_training_certified','counts':{},'sha256':{}}
    for s,items in accepted.items():
        b=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in items).encode(); (out/f'{s}.jsonl').write_bytes(b); m['counts'][s]=len(items); m['sha256'][s]=hashlib.sha256(b).hexdigest()
    (out/'manifest.json').write_text(json.dumps(m,indent=2),encoding='utf8'); return m
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('root',type=Path); p.add_argument('--export',type=Path); p.add_argument('--review',type=Path); p.add_argument('--release',type=Path); a=p.parse_args()
    if a.review and a.release: print(json.dumps(release(a.root,a.review,a.release),indent=2))
    elif a.export: export(a.root,a.export); print(json.dumps(audit(a.root),indent=2))
    else: print(json.dumps(audit(a.root),indent=2))
