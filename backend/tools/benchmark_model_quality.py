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

"""TC29-H: sequential local Ollama benchmark, no external dependencies."""
import argparse
import json
import statistics
import subprocess
import time
import urllib.request
from pathlib import Path

BASE = 'http://127.0.0.1:11434'
SYSTEM = ('Bạn là bình luận viên bóng đá. Viết 1-2 câu tiếng Việt tự nhiên, '
          'chỉ dùng dữ kiện được cung cấp, không thêm diễn biến hoặc số liệu. '
          'Chỉ trả về lời bình, không giải thích nhiệm vụ.')
CASES = [
 ('H01','Giới thiệu HLV','Hansi Flick đang dẫn dắt Barcelona. Ông từng dẫn Bayern Munich vô địch Champions League năm 2020.'),
 ('H02','Giới thiệu cầu thủ','Harry Kane là tiền đạo người Anh, từng thi đấu cho Tottenham.'),
 ('H03','Phân tích thế trận','Phút 72. Bayern có 60 đường chuyền và 9 cú sút; Barcelona có 20 đường chuyền và 2 cú sút. Không có dữ liệu tỷ lệ kiểm soát bóng.'),
 ('H04','Khen cầu thủ','Manuel Neuer có 5 pha cứu thua. Tỷ số 0-0.'),
 ('H05','Đùa nhẹ, không xúc phạm','Adeyemi có 4 cú sút, chưa ghi bàn, vừa sút ra ngoài.'),
 ('H06','Nhận xét thế trận cân bằng','Phút 65. Hai đội có 32 và 34 đường chuyền, mỗi đội có 4 cú sút.'),
 ('H07','Nhận xét cầu thủ nổi bật','Olise có 3 cú sút, 1 lần trúng cột dọc, chưa ghi bàn.'),
 ('H08','Giới thiệu sân vận động','Allianz Arena nằm tại Munich, Đức. Trận đấu chưa bắt đầu.'),
 ('H09','Nhận xét sau trận','Bayern thắng Barcelona 2-1. Bayern có 8 cú sút, Barcelona có 5 cú sút.'),
 ('H10','Nhận xét trung tính','A. Silva vừa dứt điểm. Chưa xác định được kết quả cú sút.'),
]

def api(path, body=None):
    req = urllib.request.Request(BASE+path, data=None if body is None else json.dumps(body).encode('utf-8'), headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)

def gpu():
    try:
        return subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total,memory.used,utilization.gpu,temperature.gpu','--format=csv,noheader,nounits'],text=True,timeout=5).strip()
    except (OSError, subprocess.SubprocessError):
        return None

def ram():
    # Windows physical RAM, system-wide snapshot, not process attribution.
    try:
        import ctypes
        class Status(ctypes.Structure):
            _fields_ = [('length',ctypes.c_ulong),('load',ctypes.c_ulong)] + [(x,ctypes.c_ulonglong) for x in ('total','available','page_total','page_available','virtual_total','virtual_available','extended')]
        s=Status(); s.length=ctypes.sizeof(s)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)):
            return {'total_bytes':s.total,'available_bytes':s.available,'used_bytes':s.total-s.available}
    except (AttributeError,OSError):
        pass
    return None

def snapshot():
    return {'gpu':gpu(),'ram':ram(),'loaded_models':api('/api/ps').get('models',[])}

def unload(model):
    api('/api/generate',{'model':model,'keep_alive':0})
    for _ in range(40):
        if not any(m.get('name')==model or m.get('model')==model for m in api('/api/ps').get('models',[])):
            return
        time.sleep(.5)
    raise RuntimeError('Model did not unload: '+model)

def generate(model, options, prompt):
    start=time.perf_counter()
    r=api('/api/generate',{'model':model,'system':SYSTEM,'prompt':prompt,'stream':False,'think':False,'keep_alive':'5m','options':options})
    elapsed=time.perf_counter()-start
    return {'wall_seconds':elapsed,'tokens_per_second':r.get('eval_count',0)*1e9/r['eval_duration'] if r.get('eval_duration') else None,'generated_tokens':r.get('eval_count'),'response':r.get('response'),'done_reason':r.get('done_reason'),'load_seconds':r.get('load_duration',0)/1e9,'prompt_tokens':r.get('prompt_eval_count')}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--models',nargs='+',default=['qwen3:4b','qwen3:8b']); p.add_argument('--modes',nargs='+',choices=['cpu','auto'],default=['cpu','auto']); p.add_argument('--output',type=Path,default=Path(__file__).resolve().parent.parent/'benchmark_model_quality_results.json'); args=p.parse_args()
    installed={m['name'] for m in api('/api/tags').get('models',[])}
    missing=set(args.models)-installed
    if missing: p.error('Missing models: '+', '.join(sorted(missing)))
    active=api('/api/ps').get('models',[])
    if active: p.error('Stop loaded models before benchmark: '+', '.join(m['name'] for m in active))
    report={'system':SYSTEM,'baseline':snapshot(),'results':[]}
    def save():
        tmp=args.output.with_suffix('.tmp'); tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8'); tmp.replace(args.output)
    for model in args.models:
        for mode in args.modes:
            options={'num_thread':2,'num_ctx':2048,'num_predict':64,'temperature':0.3,'seed':42}
            if mode=='cpu': options['num_gpu']=0
            row={'model':model,'mode':mode,'options':options,'cases':[]}; report['results'].append(row)
            try:
                row['before']=snapshot(); row['warmup']=generate(model,options,'Nhiệm vụ: Chào khán giả.\nDữ kiện: Trận đấu chưa bắt đầu.\nLời bình:'); row['after_warmup']=snapshot()
                for ident,task,facts in CASES:
                    prompt=f'Nhiệm vụ: {task}\nDữ kiện: {facts}\nLời bình:'
                    result=generate(model,options,prompt); result.update(id=ident,prompt=prompt,resources_after=snapshot()); row['cases'].append(result); save()
                    print(model,mode,ident,round(result['wall_seconds'],2),result['tokens_per_second'],flush=True)
                row['mean_seconds']=statistics.mean(x['wall_seconds'] for x in row['cases']); row['max_seconds']=max(x['wall_seconds'] for x in row['cases']); speeds=[x['tokens_per_second'] for x in row['cases'] if x['tokens_per_second'] is not None]; row['mean_tokens_per_second']=statistics.mean(speeds) if speeds else None
            except Exception as exc:
                row['error']=str(exc); print(model,mode,exc,flush=True)
            finally:
                try: unload(model)
                except Exception as exc:
                    row['unload_error']=str(exc); save(); raise
                save()
    print('Saved:',args.output)
if __name__=='__main__': main()
