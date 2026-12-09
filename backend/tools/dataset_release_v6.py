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

"""Offline schema-v2 review gate. No automatic approval or runtime dependency."""
import argparse,csv,json,hashlib,re
from pathlib import Path
from collections import Counter
try:
    from .aifc_dataset_review import load,flags,norm,SPLITS
except ImportError:
    from aifc_dataset_review import load,flags,norm,SPLITS

def target(raw,facts):
    obj=json.loads(raw)
    if not isinstance(obj,dict) or set(obj)!={'action','commentary'} or obj['action'] not in ('SPEAK','SKIP') or not isinstance(obj['commentary'],str): raise ValueError('invalid target schema')
    if bool(obj['commentary'].strip()) != (obj['action']=='SPEAK'): raise ValueError('action/commentary mismatch')
    if obj['action']=='SPEAK' and (facts.get('paused') is True or facts.get('new_information') is False): raise ValueError('must skip paused/repeated information')
    return obj

def audit(root):
    rows=load(root); warnings=Counter(); duplicates={}; invalid=[]
    for key,(split,r) in rows.items():
        facts=json.loads(r['messages'][1]['content'])['facts']
        try: obj=target(r['messages'][2]['content'],facts)
        except ValueError as e: invalid.append({'id':key,'error':str(e)}); continue
        warnings.update(flags(r))
        if obj['action']=='SPEAK': duplicates.setdefault(norm(obj['commentary']),[]).append(key)
    return dict(rows=len(rows),warnings=dict(warnings),invalid=invalid,duplicate_commentary=[v for v in duplicates.values() if len(v)>1],status='manual_review_required')

def release(root,review,out,reviewer):
    if not reviewer.strip(): raise ValueError('reviewer required')
    rows=load(root); accepted={s:[] for s in SPLITS}; seen=set()
    with open(review,encoding='utf-8-sig',newline='') as f:
        for d in csv.DictReader(f):
            key=d['id']
            if key not in rows or key in seen: raise ValueError('unknown or duplicate ID')
            seen.add(key); split,r=rows[key]; msg=r['messages']
            if (d['split'],d['group'],d['topic'],d['input'],d['target'])!=(split,r['group'],r['topic'],msg[1]['content'],msg[2]['content']): raise ValueError('review source mismatch')
            decision=d['decision'].strip().lower()
            if decision not in ('approve','reject','edit'): raise ValueError('explicit decision required')
            if split!='train' and decision!='approve': raise ValueError('frozen evaluation requires a separate revision')
            if decision=='reject': continue
            if decision=='edit': msg[2]['content']=d['edited_target'].strip()
            obj=target(msg[2]['content'],json.loads(msg[1]['content'])['facts'])
            if set(flags(r))-{'check_repetition','missing_previous_score'}: raise ValueError('hard flag remains: '+key)
            accepted[split].append(r)
    if seen!=set(rows) or not all(accepted.values()): raise ValueError('incomplete review or empty split')
    out=Path(out); out.mkdir(parents=True,exist_ok=False)
    manifest=dict(status='reviewed_candidate_not_training_certified',reviewer=reviewer,counts={},sha256={})
    for s,rs in accepted.items():
        b=(Path(root)/f'{s}.jsonl').read_bytes() if s!='train' else ''.join(json.dumps(dict(messages=r['messages']),ensure_ascii=False)+'\n' for r in rs).encode()
        (out/f'{s}.jsonl').write_bytes(b); manifest['counts'][s]=len(rs); manifest['sha256'][s]=hashlib.sha256(b).hexdigest()
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8'); return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]/'data/aifc_dataset/0.6.0'); p.add_argument('--review',type=Path); p.add_argument('--output',type=Path); p.add_argument('--reviewer',default=''); a=p.parse_args()
    if bool(a.review)!=bool(a.output): p.error('review and output required together')
    print(json.dumps(release(a.root,a.review,a.output,a.reviewer) if a.review else audit(a.root),ensure_ascii=False,indent=2))
