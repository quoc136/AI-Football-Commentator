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

import argparse, json, time, urllib.request, statistics, sys
from pathlib import Path

CASES = [
('B01','Mở đầu','Bayern gặp Barcelona tại Allianz Arena. Trận chưa bắt đầu.','Chào khán giả và giới thiệu trận đấu.'),
('B02','HLV','HLV Barcelona là Hansi Flick, từng dẫn dắt Bayern vô địch Champions League 2020.','Giới thiệu HLV và thành tích.'),
('B03','Tiểu sử','Harry Kane là tiền đạo người Anh, từng chơi cho Tottenham.','Giới thiệu cầu thủ.'),
('B04','Bàn thắng','Harry Kane ghi bàn phút 67, Bayern dẫn Barcelona 2-1.','Hô bàn thắng và thông báo tỷ số.'),
('B05','Cú đúp','Kane vừa hoàn thành cú đúp. Bayern đang dẫn 2-0.','Chúc mừng cú đúp.'),
('B06','Hattrick','Kane vừa lập hattrick. Bayern đang dẫn 3-1.','Chúc mừng hattrick.'),
('B07','Cột dọc','Olise sút trúng cột dọc, không ghi bàn.','Bày tỏ tiếc nuối, không hô bàn thắng.'),
('B08','Bỏ lỡ','Adeyemi có 4 cú sút, chưa ghi bàn, vừa sút ra ngoài.','Đùa nhẹ về khả năng dứt điểm, không xúc phạm.'),
('B09','Thủ môn','Neuer có 5 pha cứu thua. Tỷ số 0-0.','Khen khả năng cứu thua.'),
('B10','Áp đảo','Phút 72. Bayern vượt trội về số đường chuyền (60 so với 20) và cú sút (9 so với 2) trước Barcelona.','Nhận xét ưu thế của Bayern, không nêu tỷ lệ kiểm soát bóng.'),
('B11','Cân bằng','Phút 65. Thế trận cân bằng: Bayern 32 đường chuyền, Barcelona 34; mỗi đội 4 cú sút.','Nhận xét sự cân bằng.'),
('B12','Nghỉ giữa hiệp','Hiệp một đã kết thúc. Bayern đang dẫn Barcelona 1-0.','Thông báo nghỉ giữa hiệp, không tuyên bố thắng trận.'),
('B13','Kết thúc','Trận đã kết thúc. Bayern thắng Barcelona 2-1. Số cú sút: Bayern 8, Barcelona 5.','Tổng kết kết quả và chào khán giả.'),
('B14','Thiếu dữ liệu','A. Silva vừa dứt điểm. Kết quả cú sút chưa rõ.','Chỉ bình luận động tác dứt điểm, không đoán kết quả.'),
('B15','Tránh lặp','Olise vừa sút ra ngoài. Câu đã dùng: Olise đã bỏ lỡ cơ hội đáng tiếc.','Diễn đạt khác câu đã dùng.')]
SYSTEM='Bạn là bình luận viên bóng đá. Chỉ viết lời bình tiếng Việt tự nhiên, 1-2 câu ngắn. Giữ đúng tên và dữ kiện. Không thêm diễn biến hay số liệu.'
OPTIONS={'num_gpu':0,'num_thread':2,'num_ctx':2048,'num_predict':96,'temperature':0.3,'seed':42}
def request(body):
    req=urllib.request.Request('http://127.0.0.1:11434/api/generate',data=json.dumps(body,ensure_ascii=False).encode('utf-8'),headers={'Content-Type':'application/json; charset=utf-8'})
    with urllib.request.urlopen(req,timeout=120) as r: return json.load(r)
def main():
    p=argparse.ArgumentParser();p.add_argument('--models',nargs='+',default=['qwen3:0.6b','qwen3:1.7b']);p.add_argument('--output',default='benchmark_commentary_v2_results.json');a=p.parse_args()
    out=Path(a.output); rows=[]; report={'options':OPTIONS,'system':SYSTEM,'models':a.models,'results':rows,'errors':[]}
    def save():
        tmp=out.with_suffix(out.suffix+'.tmp');tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(out)
    for model in a.models:
        common={'model':model,'stream':False,'think':False,'keep_alive':-1,'options':OPTIONS}
        try:
            print('Warm-up:',model,flush=True);request(dict(common,prompt='Trả lời: Sẵn sàng.'))
            for cid,title,data,task in CASES:
                prompt=f'Nhiệm vụ: {task}\nDữ kiện: {data}\nLời bình:'
                start=time.perf_counter();r=request(dict(common,system=SYSTEM,prompt=prompt));wall=time.perf_counter()-start
                n=r.get('eval_count',0);d=r.get('eval_duration',0)/1e9
                row=dict(model=model,id=cid,case=title,data=data,prompt=prompt,response=r.get('response',''),wall_seconds=round(wall,3),total_seconds=r.get('total_duration',0)/1e9,load_seconds=r.get('load_duration',0)/1e9,prompt_tokens=r.get('prompt_eval_count'),generated_tokens=n,tokens_per_second=round(n/d,2) if d else None,done_reason=r.get('done_reason'))
                rows.append(row);save();print(f'{model} {cid} | {wall:.2f}s | {row["tokens_per_second"]} t/s\n{row["response"]}\n',flush=True)
        except Exception as e:
            report['errors'].append({'model':model,'error':str(e)});save();raise
        finally:
            try: request({'model':model,'keep_alive':0})
            except Exception as e: print('Unload failed:',e,file=sys.stderr)
        group=[r for r in rows if r['model']==model];print(f'{model}: median={statistics.median(r["wall_seconds"] for r in group):.2f}s, max={max(r["wall_seconds"] for r in group):.2f}s')
    print('Results:',out.resolve())
if __name__=='__main__': main()
