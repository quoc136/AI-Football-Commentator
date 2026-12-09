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

"""Offline diagnostic, uses existing benchmark_tc33.py; no runtime changes."""
import json, pathlib, argparse, urllib.request, statistics, copy
import benchmark_tc33 as base

def normalize(row):
    p=json.loads(row['messages'][1]['content']); c=row['case']
    if 'facts' in p: return p
    f=dict(p); topic='event'
    if c=='goal': f={'event':'GOAL','player':p['player'],'previous_score':[int(x) for x in p['before'].split('-')],'current_score':[int(x) for x in p['after'].split('-')],'minute':p['minute']}
    elif c in ('unknown_shot','post'): f={'event':'SHOT_UNKNOWN' if c=='unknown_shot' else 'SHOT_POST','player':p['player']}
    elif c in ('save','humor'): topic='player_performance'; f.pop('event',None)
    elif c=='analysis': topic='analysis'; f=dict(home=p['home'],away=p['away'],home_passes=p['passes'][0],away_passes=p['passes'][1],home_shots=p['shots'][0],away_shots=p['shots'][1],possession=None)
    elif c=='greeting': topic='greeting'
    elif c=='coach': topic='coach'; f=dict(name=p['coach'],achievement=p['verified_fact'])
    elif c=='sub': f=dict(event='SUBSTITUTION',player_in=p['in'],player_out=p['out'],confirmed=p['confirmed'])
    elif c=='repeat': topic=f.pop('topic')
    elif c=='fulltime': topic='fulltime'; f.pop('phase'); f['score']=[int(x) for x in p['score'].split('-')]
    return dict(topic=topic,facts=f)

def enrich(p):
    f=p['facts']; t=p['topic']; e=f.get('event'); notes=[]
    if f.get('paused') or f.get('already_commentated') or (e=='SUBSTITUTION' and f.get('confirmed') is False): return 'Không bình luận vì đang tạm dừng, đã nói hoặc thay người chưa xác nhận.'
    if e=='GOAL':
        a,b=f['current_score']; old=f['previous_score']; notes.append(f"{f['player']} ghi bàn"+(f" cho {f['beneficiary']}" if f.get('beneficiary') else '')+f"; tỷ số {a}-{b}; phút {f['minute']}.")
        if a==b: notes.append('Bàn gỡ hòa.')
        elif f.get('beneficiary') in (f.get('home'),f.get('away')) and f.get('beneficiary'):
            diff=(a-b) if f['beneficiary']==f['home'] else (b-a)
            notes.append(f"Đội ghi bàn {'dẫn' if diff>0 else 'vẫn thua'} {abs(diff)} bàn.")
    elif e in ('SHOT_POST','SHOT_UNKNOWN'): notes.append(f"{f.get('player') or f.get('team')} dứt điểm. "+('Bóng trúng cột dọc, không xác nhận bàn thắng.' if e=='SHOT_POST' else 'Chưa biết kết quả cú sút.'))
    elif e=='SUBSTITUTION': notes.append(f"{f['player_in']} vào sân thay {f['player_out']}.")
    elif t=='analysis': notes.append(f"{f['home']}: {f['home_passes']} đường chuyền, {f['home_shots']} cú sút; {f['away']}: {f['away_passes']} đường chuyền, {f['away_shots']} cú sút. Không có tỷ lệ kiểm soát bóng.")
    elif t=='player_performance':
        notes.append(f['player']+': '+', '.join(f"{f[k]} {v}" for k,v in [('goals','bàn thắng'),('shots','cú sút'),('saves','pha cứu thua')] if k in f)+'.')
        if f.get('goals') in (3,4): notes.append('Hat-trick.' if f['goals']==3 else 'Bàn thứ tư, poker.')
    elif t=='fulltime':
        a,b=f['score']; notes.append(f"Hết giờ: {f['home']} {a}-{b} {f['away']}. "+('Hai đội hòa.' if a==b else (f['home'] if a>b else f['away'])+' thắng.'))
    elif t=='greeting': notes.append(f"Chào sân trước trận {f['home']} gặp {f['away']}. Chưa có diễn biến trận đấu.")
    elif t=='coach': notes.append(f"{f['name']}: {f['achievement']}.")
    return ' '.join(notes)

def show(model):
    req=urllib.request.Request('http://127.0.0.1:11434/api/show',data=json.dumps({'model':model}).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=30) as r: d=json.load(r)
    return {k:d.get(k) for k in ('template','parameters','details','model_info')}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data',default='TC32B_data.zip');ap.add_argument('--output',default='benchmark_tc33b_results.json');a=ap.parse_args();out=pathlib.Path(a.output)
    if out.exists(): ap.error('Output exists; use --output with a new name')
    rows=base.cases(a.data); system=next(r['messages'][0]['content'] for r in rows if r['suite']=='heldout'); model='aifc-native:0.1-a'; result={'metadata':{},'results':[]}
    def save():
        tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(out)
    for m in base.MODELS: result['metadata'][m]=show(m)
    save()
    try:
        result['warmup']=base.run(model,[{'role':'system','content':system},{'role':'user','content':'{"topic":"event","facts":{"paused":true}}'}]);save()
        for mode in ('normalized','enriched'):
            for row in rows:
                p=normalize(row); note=enrich(p) if mode=='enriched' else ''
                s=system+ (' Dữ kiện diễn giải: '+note if note else '')
                messages=[dict(role='system',content=s),dict(role='user',content=json.dumps(p,ensure_ascii=False,sort_keys=True))]
                try:
                    r=base.run(model,messages);r['action_correct']=r['valid'] and r['parsed']['action']==row['expected']
                except Exception as e:r={'error':str(e)}
                result['results'].append(dict(row,mode=mode,messages=messages,derived_note=note,**r));save();print(mode,row['case'],round(r.get('wall_seconds',0),2),r.get('parsed',r.get('error')),flush=True)
    finally:
        try:base.request(dict(model=model,messages=[],keep_alive=0,stream=False))
        except Exception as e:result['unload_error']=str(e);save()
    for mode in ('normalized','enriched'):
        rr=[r for r in result['results'] if r['mode']==mode];times=[r['wall_seconds'] for r in rr if 'wall_seconds' in r];print(mode,'valid',sum(bool(r.get('valid')) for r in rr),'action',sum(bool(r.get('action_correct')) for r in rr),'mean',statistics.mean(times) if times else None)
    print(out.resolve())
if __name__=='__main__':main()
