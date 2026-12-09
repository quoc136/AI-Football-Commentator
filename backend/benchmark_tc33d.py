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

import json, time, statistics, urllib.request, argparse
from pathlib import Path
MODELS=['qwen2.5:1.5b','aifc-native:0.1-a','qwen2.5:3b','qwen3.5:2b']
SYSTEM='Bạn là bình luận viên bóng đá truyền hình tiếng Việt, giàu cảm xúc, dí dỏm, có cá tính. Sáng tạo cách diễn đạt, không sáng tạo dữ kiện. Không bịa tỷ số, cầu thủ, diễn biến hay thành tích. Chỉ bình luận 1-3 câu tự nhiên, phù hợp phong cách yêu cầu, không giải thích nhiệm vụ.'
CASES=[('goal','Phút 90, Duy ghi bàn cho đội Lam, gỡ hòa từ 0-1 thành 1-1. Bình luận bùng nổ.'),('humor','Minh sút 5 lần, chưa ghi bàn. Bình luận dí dỏm, không xúc phạm.'),('analysis','Bayern có 60 đường chuyền, 2 cú sút; Barcelona có 15 đường chuyền, 8 cú sút. Chưa có số liệu kiểm soát bóng. Phân tích sự tương phản.'),('poem','Chào sân trận Porto gặp Lyon. Viết lời chào có chất thơ tự nhiên, không bịa lịch sử.'),('comeback','Đội Hổ từng thua 0-3, nay An ghi bàn gỡ hòa 3-3 phút 89. Kể câu chuyện trở lại.'),('post','Lâm sút trúng cột dọc, không ghi bàn. Bình luận tiếc nuối.'),('late_loss','Phút 90, Nam ghi bàn cho đội Sói, rút ngắn tỷ số từ 0-5 thành 1-5. Cảm xúc phù hợp.'),('coach','Hansi Flick vô địch Champions League năm 2020 cùng Bayern Munich. Chỉ dùng thành tích này để giới thiệu.'),('milestone','Riva ghi bàn thứ tư trong trận, hoàn tất poker. Trước đó đã thông báo hat-trick.'),('fulltime','Hết trận, đội Lam 2-3 đội Đỏ. Đội Đỏ thắng. Lời kết tự nhiên.'),('save','Thủ môn Vũ đã có 6 pha cứu thua trong trận. Khen ngợi.'),('unknown','Hải vừa dứt điểm, chưa rõ kết quả. Không suy đoán kết quả.')]
def api(path, payload=None):
    req=urllib.request.Request('http://127.0.0.1:11434/api/'+path, data=None if payload is None else json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=120) as r:return json.load(r)
def run(model,case,temp,fmt,seed):
    name,facts=case
    p={'model':model,'stream':False,'think':False,'keep_alive':'5m','messages':[{'role':'system','content':SYSTEM+ (' Trả JSON với duy nhất trường commentary.' if fmt=='json' else ' Chỉ trả văn bản thuần.')},{'role':'user','content':facts}], 'options':{'temperature':temp,'num_thread':2,'num_gpu':0,'num_ctx':2048,'num_predict':128,'seed':seed}}
    if fmt=='json':p['format']={'type':'object','properties':{'commentary':{'type':'string'}},'required':['commentary'],'additionalProperties':False}
    start=time.perf_counter(); out={'model':model,'case':name,'facts':facts,'temperature':temp,'format':fmt,'seed':seed}
    try:
        r=api('chat',p); msg=r.get('message',{}); raw=msg.get('content',''); txt=raw
        if fmt=='json':
            obj=json.loads(raw); txt=obj['commentary']; assert isinstance(txt,str)
        out.update(text=txt,raw=raw,thinking=msg.get('thinking',''),done_reason=r.get('done_reason'),load_seconds=r.get('load_duration',0)/1e9,eval_count=r.get('eval_count'),valid=bool(txt.strip()) and not msg.get('thinking') and r.get('done_reason')=='stop')
    except Exception as e:out.update(error=str(e),valid=False)
    out['wall_seconds']=time.perf_counter()-start
    return out
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--dry-run',action='store_true'); a=ap.parse_args()
    # Full factorial on four diagnostic cases, then fixed balanced setting on eight others and repeated seeds for creativity.
    jobs=[(c,t,f,42) for c in CASES[:4] for t in (.3,.6,.9) for f in ('text','json')]+[(c,.6,'text',42) for c in CASES[4:]]+[(c,.9,'text',s) for c in CASES[:2] for s in (43,44)]
    if a.dry_run:print(f'{len(jobs)} per model, {len(jobs)*len(MODELS)} total');return
    available={x['name'] for x in api('tags')['models']}; missing=set(MODELS)-available
    if missing:raise SystemExit(f'Missing models: {missing}')
    result={'config':{'threads':2,'gpu':0,'context':2048},'models':{},'results':[]}; path=Path('benchmark_tc33d_results.json')
    def save():
        tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(path)
    for model in MODELS:
        try:
            for active in api('ps').get('models',[]):api('generate',{'model':active['name'],'keep_alive':0})
            result['models'][model]={'show':api('show',{'model':model})}
            result['models'][model]['warmup']=run(model,('warmup','Chào mừng quý vị đến với trận đấu giữa đội Lam và đội Đỏ.'),.3,'text',42)
            result['models'][model]['loaded']=api('ps');save()
            for i,(c,t,f,s) in enumerate(jobs,1):
                row=run(model,c,t,f,s);result['results'].append(row);save();print(f'{model} {i}/{len(jobs)} {c[0]} {t} {f}: {row["wall_seconds"]:.2f}s valid={row["valid"]}',flush=True)
        finally:
            try:api('generate',{'model':model,'keep_alive':0})
            except Exception as e:print('Unload error:',e)
    for m in MODELS:
        rows=[r for r in result['results'] if r['model']==m];print(m, 'valid',sum(r['valid'] for r in rows),'/',len(rows),'mean',round(statistics.mean(r['wall_seconds'] for r in rows),2))
    print(path.resolve())
if __name__=='__main__':main()
