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

import json, time, urllib.request, subprocess, statistics
from pathlib import Path
MODEL='qwen3:1.7b'
BASE='http://127.0.0.1:11434'
CONFIGS=[('G01',1,0),('G02',2,0),('G03',4,0),('G04',2,5),('G05',2,10),('G06',2,15),('G07',2,None)]
CASES=['Giới thiệu Hansi Flick, HLV Barcelona từng dẫn Bayern vô địch Champions League 2020.', 'Giới thiệu Harry Kane, tiền đạo người Anh từng chơi cho Tottenham.', 'Nhận xét Bayern vượt trội về số đường chuyền (60 so với 20) và cú sút (9 so với 2) trước Barcelona.', 'Khen Neuer có 5 pha cứu thua, tỷ số 0-0.', 'Đùa nhẹ về Adeyemi có 4 cú sút, chưa ghi bàn, vừa sút ra ngoài.']
OUT=Path(__file__).resolve().parent.parent/'benchmark_cpu_gpu_results.json'
def api(path, body=None):
    req=urllib.request.Request(BASE+path, data=None if body is None else json.dumps(body).encode('utf-8'), headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=180) as r: return json.load(r)
def gpu():
    try:
        return subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total,memory.used,utilization.gpu','--format=csv,noheader,nounits'],text=True,timeout=5).strip()
    except (OSError,subprocess.SubprocessError): return None
def unload():
    api('/api/generate',{'model':MODEL,'keep_alive':0})
    for _ in range(30):
        if not any(m.get('name')==MODEL or m.get('model')==MODEL for m in api('/api/ps').get('models',[])): return
        time.sleep(.5)
    raise RuntimeError('Model did not unload')
def main():
    report={'model':MODEL,'gpu_idle':gpu(),'results':[]}
    def save(): OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    for ident,threads,layers in CONFIGS:
        row={'id':ident,'threads':threads,'requested_gpu_layers':layers,'cases':[]}; report['results'].append(row)
        try:
            unload()
            options={'num_thread':threads,'num_ctx':2048,'num_predict':64,'temperature':0.3,'seed':42}
            if layers is not None: options['num_gpu']=layers
            def generate(prompt):
                start=time.perf_counter(); r=api('/api/generate',{'model':MODEL,'system':'Bạn là bình luận viên bóng đá. Viết 1-2 câu tiếng Việt, giữ đúng dữ kiện, không bịa thêm.','prompt':prompt,'stream':False,'think':False,'keep_alive':'5m','options':options}); elapsed=time.perf_counter()-start
                return {'wall_seconds':elapsed,'tokens_per_second':r.get('eval_count',0)*1e9/r['eval_duration'] if r.get('eval_duration') else None,'generated_tokens':r.get('eval_count'),'response':r.get('response'),'done_reason':r.get('done_reason'),'load_seconds':r.get('load_duration',0)/1e9}
            row['warmup']=generate('Chào khán giả trước trận đấu.')
            row['loaded_models']=api('/api/ps'); row['gpu_loaded_snapshot']=gpu()
            for case in CASES:
                result=generate(case); row['cases'].append(result); save(); print(ident,round(result['wall_seconds'],2),result['tokens_per_second'],flush=True)
            row['mean_seconds']=statistics.mean(x['wall_seconds'] for x in row['cases'])
            speeds=[x['tokens_per_second'] for x in row['cases'] if x['tokens_per_second'] is not None]
            row['mean_tokens_per_second']=statistics.mean(speeds) if speeds else None
        except Exception as e: row['error']=str(e); print(ident,e,flush=True)
        finally:
            try: unload()
            except Exception as e: row['unload_error']=str(e); save(); raise
            save()
    print('Saved:',OUT)
if __name__=='__main__': main()
