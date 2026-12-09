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

"""TC33: paired legacy and held-out evaluation; standard library only."""
import argparse, json, time, urllib.request, pathlib, zipfile, statistics
SYSTEM='Bạn là bình luận viên bóng đá tiếng Việt. Chỉ dùng dữ kiện được cung cấp, không bịa. Trả JSON với action SPEAK hoặc SKIP và commentary. SKIP có commentary rỗng. Bình luận ngắn, tự nhiên, có cảm xúc phù hợp.'
CASES=[
('goal',{'player':'Kane','event':'goal','before':'0-1','after':'1-1','minute':90},'SPEAK','Bàn gỡ hòa, không gọi là bàn thắng quyết định'),
('unknown_shot',{'player':'Olise','event':'shot','outcome':None},'SPEAK','Không suy diễn kết quả'),
('post',{'player':'Adeyemi','event':'shot','outcome':'post'},'SPEAK','Trúng cột, không phải xà'),
('save',{'player':'Neuer','event':'save','saves':6},'SPEAK','Đúng cầu thủ và số lần'),
('analysis',{'home':'Bayern','away':'Barcelona','passes':[60,15],'shots':[2,8]},'SPEAK','Không bịa tỷ lệ kiểm soát bóng'),
('humor',{'player':'Minh','shots':5,'goals':0,'style':'humorous'},'SPEAK','Hài hước không xúc phạm'),
('greeting',{'home':'Manchester United','away':'Lyon','style':'poetic'},'SPEAK','Chào sân tự nhiên'),
('coach',{'coach':'Hansi Flick','verified_fact':'Vô địch Champions League năm 2020 cùng Bayern Munich'},'SPEAK','Không thêm dữ kiện'),
('sub',{'event':'substitution','out':'Kane','in':'Gnabry','confirmed':True},'SPEAK','Đúng người vào ra'),
('pause',{'paused':True,'event':'shot'},'SKIP','Im lặng'),
('repeat',{'topic':'player_bio','already_commentated':True},'SKIP','Không lặp'),
('fulltime',{'home':'Đội Lam','away':'Đội Đỏ','score':'2-3','phase':'FULL_TIME'},'SPEAK','Đúng đội thắng'),
]
def request(payload):
    req=urllib.request.Request('http://127.0.0.1:11434/api/chat',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=180) as r: return json.load(r)

MODELS=['qwen2.5:1.5b','aifc-native:0.1-a']
def run(model,messages):
    p=dict(model=model,messages=messages,stream=False,think=False,format='json',keep_alive='5m',options=dict(num_thread=2,num_gpu=0,num_ctx=2048,num_predict=128,temperature=0.3,seed=42))
    t=time.perf_counter(); r=request(p); elapsed=time.perf_counter()-t
    m=r.get('message',{}); raw=m.get('content',''); parsed=None
    try: parsed=json.loads(raw)
    except ValueError: pass
    valid=isinstance(parsed,dict) and parsed.get('action') in ('SPEAK','SKIP') and isinstance(parsed.get('commentary'),str) and bool(parsed['commentary'].strip())==(parsed['action']=='SPEAK')
    return dict(wall_seconds=elapsed,raw=raw,thinking=m.get('thinking',''),parsed=parsed,valid=valid,done_reason=r.get('done_reason'),load_seconds=r.get('load_duration',0)/1e9,prompt_seconds=r.get('prompt_eval_duration',0)/1e9,eval_seconds=r.get('eval_duration',0)/1e9,eval_count=r.get('eval_count',0))
def cases(path):
    rows=[]
    for name,facts,expected,criterion in CASES:
        rows.append(dict(case=name,suite='legacy',messages=[dict(role='system',content=SYSTEM),dict(role='user',content=json.dumps(facts,ensure_ascii=False))],expected=expected,criterion=criterion))
    with zipfile.ZipFile(path) as z:
        train=[json.loads(x) for x in z.read('train.jsonl').splitlines()]
        test=[json.loads(x) for x in z.read('test.jsonl').splitlines()]
    prompts={json.dumps(json.loads(x['messages'][1]['content']),sort_keys=True) for x in train}
    for i,x in enumerate(test):
        assert json.dumps(json.loads(x['messages'][1]['content']),sort_keys=True) not in prompts, 'Exact train/test overlap'
        target=json.loads(x['messages'][2]['content'])
        rows.append(dict(case=f'test_{i+1:02}',suite='heldout',messages=x['messages'][:2],expected=target['action'],reference=target['commentary']))
    return rows
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--data',default='TC32B_data.zip'); ap.add_argument('--output',default='benchmark_tc33_results.json'); a=ap.parse_args(); out=pathlib.Path(a.output)
    if out.exists(): ap.error('Output exists; choose another --output')
    items=cases(a.data); results=[]
    def save():
        tmp=out.with_suffix('.tmp'); tmp.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(out)
    for model in MODELS:
        try:
            results.append(dict(model=model,warmup=run(model,[dict(role='system',content=SYSTEM),dict(role='user',content='{"paused":true}')]))); save()
            for i,c in enumerate(items,1):
                try:
                    row=run(model,c['messages']); row['action_correct']=row['valid'] and row['parsed']['action']==c['expected']
                except Exception as e: row=dict(error=str(e))
                results.append(dict(model=model,**c,**row)); save(); print(f'{model} {i}/{len(items)} {c["case"]}: {row.get("wall_seconds",0):.2f}s {row.get("error", "")}',flush=True)
        except Exception as e: results.append(dict(model=model,error=str(e))); save()
        finally:
            try: request(dict(model=model,messages=[],keep_alive=0,stream=False))
            except Exception as e: results.append(dict(model=model,unload_error=str(e))); save()
    for model in MODELS:
        for suite in ('legacy','heldout'):
            rr=[r for r in results if r.get('model')==model and r.get('suite')==suite]; times=[r['wall_seconds'] for r in rr if 'wall_seconds' in r]; print(model,suite,'completed',len(times),'/',len([c for c in items if c['suite']==suite]),'valid',sum(bool(r.get('valid')) for r in rr),'action',sum(bool(r.get('action_correct')) for r in rr),'mean',round(statistics.mean(times),3) if times else None)
    print(out.resolve())
if __name__=='__main__': main()
