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

"""TC31 offline model comparison; Python standard library only."""
import argparse, json, time, urllib.request, pathlib
MODELS=['qwen2.5:1.5b','qwen3.5:0.8b']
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
def run(model,facts):
    p={'model':model,'messages':[{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(facts,ensure_ascii=False)}],'stream':False,'think':False,'format':'json','keep_alive':'5m','options':{'num_thread':2,'num_gpu':0,'num_ctx':2048,'num_predict':128,'temperature':0.3,'seed':42}}
    t=time.perf_counter(); r=request(p); elapsed=time.perf_counter()-t
    m=r.get('message',{}); raw=m.get('content',''); parsed=None
    try: parsed=json.loads(raw)
    except ValueError: pass
    valid=isinstance(parsed,dict) and parsed.get('action') in ('SPEAK','SKIP') and isinstance(parsed.get('commentary'),str) and bool(parsed['commentary'].strip())==(parsed['action']=='SPEAK')
    return {'wall_seconds':elapsed,'raw':raw,'thinking':m.get('thinking',''),'parsed':parsed,'valid':valid,'done_reason':r.get('done_reason'),'load_seconds':r.get('load_duration',0)/1e9,'prompt_seconds':r.get('prompt_eval_duration',0)/1e9,'eval_seconds':r.get('eval_duration',0)/1e9,'eval_count':r.get('eval_count',0)}
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--output',default='benchmark_tc31_results.json'); args=ap.parse_args(); out=pathlib.Path(args.output); results=[]
    if out.exists(): ap.error('Output exists; choose another --output')
    for model in MODELS:
        try:
            warm=run(model,{'home':'A','away':'B','phase':'PRE_MATCH'})
            results.append({'model':model,'warmup':warm})
            for name,facts,expected,criterion in CASES:
                try:
                    row=run(model,facts); row['action_correct']=row['valid'] and row['parsed']['action']==expected
                except Exception as e: row={'error':str(e)}
                results.append(dict(model=model,case=name,facts=facts,expected=expected,criterion=criterion,**row)); print(model,name,row.get('wall_seconds'),row.get('action_correct'),row.get('error',''),flush=True)
                out.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
        except Exception as e: results.append({'model':model,'error':str(e)})
        finally:
            try: request({'model':model,'messages':[],'keep_alive':0,'stream':False})
            except Exception as e: results.append({'model':model,'unload_error':str(e)})
            out.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    print(out.resolve())
if __name__=='__main__': main()
