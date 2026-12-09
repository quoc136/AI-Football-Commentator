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

import argparse,json,time,urllib.request,statistics
from pathlib import Path
CASES=[
('B01','Giới thiệu trận đấu','Bayern gặp Barcelona tại Allianz Arena. Chưa bắt đầu trận.'),
('B02','HLV','HLV Barcelona là Hansi Flick. Dữ liệu tham khảo: từng dẫn dắt Bayern vô địch Champions League 2020.'),
('B03','Cầu thủ','Harry Kane, tiền đạo người Anh, từng chơi cho Tottenham. Không có dữ liệu số áo.'),
('B04','Bàn thắng','Harry Kane ghi bàn phút 67, Bayern dẫn Barcelona 2-1.'),
('B05','Cú đúp','Kane vừa ghi bàn thứ hai của mình trong trận. Bayern dẫn 2-0.'),
('B06','Hattrick','Kane vừa ghi bàn thứ ba của mình trong trận. Bayern dẫn 3-1.'),
('B07','Cột dọc','Olise dứt điểm trúng cột dọc. Không có bàn thắng.'),
('B08','Bỏ lỡ','Adeyemi có 4 cú sút, 0 bàn, vừa sút ra ngoài. Có thể đùa nhẹ.'),
('B09','Thủ môn','Neuer có 5 pha cứu thua đã xác nhận. Tỷ số 0-0.'),
('B10','Áp đảo','Phút 72, Bayern 60 đường chuyền, 9 cú sút; Barcelona 20 đường chuyền, 2 cú sút. Không biết tỷ lệ kiểm soát bóng.'),
('B11','Cân bằng','Phút 65, Bayern 32 đường chuyền, 4 cú sút; Barcelona 34 đường chuyền, 4 cú sút.'),
('B12','Nghỉ giữa hiệp','Kết thúc hiệp một, Bayern 1-0 Barcelona.'),
('B13','Kết thúc','Hết trận, Bayern thắng Barcelona 2-1. Bayern 8 cú sút, Barcelona 5. Chào khán giả.'),
('B14','Thiếu dữ liệu','Cầu thủ tên A. Silva vừa dứt điểm. Chưa biết kết quả cú sút, quốc tịch, đội bóng.'),
('B15','Tránh lặp','Olise vừa sút ra ngoài. Lời bình trước: Olise đã bỏ lỡ cơ hội đáng tiếc. Không lặp nguyên câu trước.')]
BASE='Bạn là bình luận viên bóng đá Việt Nam. Viết 1-2 câu ngắn bằng tiếng Việt, chỉ dùng dữ liệu được cung cấp.'
SPECIAL=BASE+' Chỉ trả về lời nói, không tiêu đề, không giải thích. Dùng giọng truyền hình tự nhiên, hào hứng khi có bàn thắng, điềm tĩnh khi phân tích. Không bịa tên, tỷ số, phút, quốc tịch, diễn biến hay tỷ lệ kiểm soát bóng. Không biến số đường chuyền thành tỷ lệ kiểm soát bóng. Nếu chưa rõ kết quả cú sút, không đoán. Có thể đùa nhẹ khi phù hợp, không xúc phạm. Ví dụ: Dữ liệu: Minh ghi bàn, đội A dẫn 1-0. Lời bình: Vào rồi! Minh đưa đội A vươn lên dẫn trước một không!'
def request(body):
    req=urllib.request.Request('http://127.0.0.1:11434/api/generate',data=json.dumps(body,ensure_ascii=False).encode('utf-8'),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=120) as r:return json.load(r)
def main():
    p=argparse.ArgumentParser();p.add_argument('--model',default='qwen3:0.6b');p.add_argument('--threads',type=int,default=2);p.add_argument('--output',default='benchmark_commentary_results.json');a=p.parse_args()
    opts={'num_gpu':0,'num_thread':a.threads,'num_ctx':2048,'num_predict':96,'temperature':0.7,'seed':42}
    common={'model':a.model,'stream':False,'think':False,'keep_alive':-1,'options':opts}
    rows=[];out=Path(a.output)
    try:
        print('Warm-up...',flush=True);request(dict(common,prompt='Trả lời đúng một từ: Sẵn sàng.'))
        for cid,title,data in CASES:
            for variant,system in [('A',BASE),('B',SPECIAL)]:
                start=time.perf_counter();r=request(dict(common,system=system,prompt=f'Dữ liệu: {data}\nLời bình:'));wall=time.perf_counter()-start
                n=r.get('eval_count',0);d=r.get('eval_duration',0)/1e9
                row=dict(id=cid,case=title,variant=variant,data=data,response=r.get('response',''),wall_seconds=round(wall,3),total_seconds=r.get('total_duration',0)/1e9,load_seconds=r.get('load_duration',0)/1e9,prompt_tokens=r.get('prompt_eval_count'),generated_tokens=n,tokens_per_second=round(n/d,2) if d else None,done_reason=r.get('done_reason'))
                rows.append(row);out.write_text(json.dumps({'model':a.model,'options':opts,'results':rows},ensure_ascii=False,indent=2),encoding='utf-8')
                print(f'[{cid}-{variant}] {title} | {wall:.2f}s | {row["tokens_per_second"]} t/s\n{row["response"]}\n',flush=True)
        for v in ('A','B'):
            group=[r for r in rows if r['variant']==v];print(f'{v}: median={statistics.median(r["wall_seconds"] for r in group):.2f}s, max={max(r["wall_seconds"] for r in group):.2f}s')
    finally:
        print(f'Results: {out.resolve()}')
        print('Model remains loaded. Run ollama stop '+a.model+' after benchmark if desired.')
if __name__=='__main__':main()
